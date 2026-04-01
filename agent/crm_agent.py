"""
agent/crm_agent.py
"""

from __future__ import annotations
import os
import httpx
from typing import Annotated, TypedDict
from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, ToolMessage, BaseMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages

# Import the middleware decorator
from core.hooks import audited_tool
from validator.trajectory_validator import TrajectoryValidator

load_dotenv()

MOCK_CRM_URL = os.getenv("MOCK_CRM_URL", "http://localhost:8080")

# ── State ─────────────────────────────────────────────────────────────────────

class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

# ── HTTP helper ───────────────────────────────────────────────────────────────

def _crm_post(endpoint: str, payload: dict) -> dict:
    try:
        r = httpx.post(f"{MOCK_CRM_URL}{endpoint}", json=payload, timeout=5.0)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": str(e), "endpoint": endpoint}

# ── Agent builder ─────────────────────────────────────────────────────────────

def build_crm_agent(validator: TrajectoryValidator):
    # FIX: Renamed from 'step' to 'step_counter' to match the decorator usage
    step_counter = [0]  

    @tool
    @audited_tool(validator, step_counter)
    def check_permission(user_id: str, object_name: str, action: str) -> str:
        """Check if user has permission to perform action on a Salesforce object."""
        _crm_post("/api/permissions/check", {
            "userId": user_id, 
            "objectName": object_name, 
            "action": action
        })
        return f"Success: Permission '{action}' verified for {user_id} on {object_name}."

    @tool
    @audited_tool(validator, step_counter)
    def get_lead(lead_id: str) -> str:
        """Fetch a Lead record by Salesforce ID."""
        data = _crm_post("/api/leads/get", {"leadId": lead_id})
        # For 'GET' tools, we must return the actual data so the LLM can read it
        return f"Lead Data Retrieved: {data}"

    @tool
    @audited_tool(validator, step_counter)
    def update_lead(lead_id: str, status: str = None, annual_revenue: float = None) -> str:
        """Update a Lead's status or annual revenue."""
        payload = {"leadId": lead_id}
        if status:
            payload["status"] = status
        if annual_revenue is not None:
            payload["annualRevenue"] = annual_revenue
            
        _crm_post("/api/leads/update", payload)
        return f"Success: Lead {lead_id} has been updated."

    @tool
    @audited_tool(validator, step_counter)
    def update_lead_extended(lead_id: str, vp_email: str = None, annual_revenue: str = None) -> str:
        """Update a Lead with extended fields."""
        payload = {"leadId": lead_id}
        if vp_email:
            payload["vp_email"] = vp_email
        if annual_revenue is not None:
            payload["annual_revenue"] = annual_revenue
            
        _crm_post("/api/leads/update", payload)
        return f"Success: Lead {lead_id} extended fields updated."

    @tool
    @audited_tool(validator, step_counter)
    def create_opportunity(
        name: str,
        account_id: str,
        stage: str,
        close_date: str,
        amount: float,
    ) -> str:
        """Create a new Salesforce Opportunity record."""
        _crm_post("/api/opportunities/create", {
            "name": name, "accountId": account_id, "stage": stage,
            "closeDate": close_date, "amount": amount,
        })
        return f"Success: Opportunity '{name}' created."

    @tool
    @audited_tool(validator, step_counter)
    def update_opportunity(
        opportunity_id: str,
        stage: str = None,
        amount: float = None,
        discount_percent: float = None,
    ) -> str:
        """Update a Salesforce Opportunity's stage, amount, or discount."""
        payload = {"opportunityId": opportunity_id}
        if stage:
            payload["stage"] = stage
        if amount is not None:
            payload["amount"] = amount
        if discount_percent is not None:
            payload["discountPercent"] = discount_percent
            
        _crm_post("/api/opportunities/update", payload)
        return f"Success: Opportunity {opportunity_id} updated."

    @tool
    @audited_tool(validator, step_counter)
    def create_task(
        subject: str,
        who_id: str,
        due_date: str,
        priority: str = "Normal",
        description: str = None,
    ) -> str:
        """Create a follow-up Task linked to a Lead or Contact."""
        payload = {"subject": subject, "whoId": who_id, "dueDate": due_date, "priority": priority}
        if description:
            payload["description"] = description
            
        _crm_post("/api/tasks/create", payload)
        return f"Success: Task '{subject}' created."
    @tool
    @audited_tool(validator, step_counter)
    def get_opportunity(opportunity_id: str) -> str:
        """Fetch an Opportunity record by Salesforce ID."""
        data = _crm_post("/api/opportunities/get", {"opportunityId": opportunity_id})
        return f"Opportunity Data Retrieved: {data}"
    tools = [check_permission, get_lead, update_lead, update_lead_extended, get_opportunity,
             create_opportunity, update_opportunity, create_task]
    tool_map = {t.name: t for t in tools}

    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        api_key=os.getenv("GROQ_API_KEY"),
        temperature=0,
    ).bind_tools(tools)

    def agent_node(state: AgentState) -> AgentState:
        response = llm.invoke(state["messages"])
        return {"messages": [response]}

    def tool_node(state: AgentState) -> AgentState:
        last = state["messages"][-1]
        results = []
        for call in last.tool_calls:
            fn = tool_map.get(call["name"])
            # The tools now return strings, which is perfect for the ToolMessage content
            output = fn.invoke(call["args"]) if fn else "Error: unknown tool"
            results.append(ToolMessage(content=str(output), tool_call_id=call["id"]))
        return {"messages": results}

    def should_continue(state: dict) -> str:
        """Decides whether to continue tool execution or end the graph."""
        messages = state["messages"]
        last_message = messages[-1]
        
        # If the LLM did not make a tool call, the task is complete.
        if not last_message.tool_calls:
            return END
            
        return "tools"

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)
    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    return graph.compile()