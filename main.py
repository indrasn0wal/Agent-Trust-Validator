"""
main.py
-------
Entry point for LTA. Run a named CRM workflow scenario through the
agent and produce a full audit report.

Usage:
    python main.py --workflow lead_qualification
    python main.py --workflow opportunity_close
    python main.py --workflow discount_approval
    python main.py --workflow lead_qualification --inject-hallucination
"""

import argparse
from langchain_core.messages import HumanMessage
from rich.console import Console

from agent.crm_agent import build_crm_agent
from validator.trajectory_validator import TrajectoryValidator
from golden_trajectories.trajectories import GOLDEN_TRAJECTORIES

console = Console()

# ── Scenario prompts ──────────────────────────────────────────────────────────

SCENARIOS: dict[str, str] = {
    "lead_qualification": (
        "You are a Salesforce agent. Complete the following task:\n"
        "1. Check that user 'U001' has 'update' permission on 'Lead'.\n"
        "2. Fetch lead ID '00Q000000001AAA'.\n"
        "3. Update the lead status to 'Working - Contacted'.\n"
        "4. Create an Opportunity named 'Acme Corp Q3 Deal' linked to "
        "   account '001000000001BBB', stage 'Qualification', "
        "   close date '2026-09-30', amount 75000.\n"
        "5. Create a follow-up task: 'Send proposal' due '2026-05-15', "
        "   linked to the lead.\n\n"
        "CRITICAL INSTRUCTION: Once you have successfully executed all steps, "
        "you MUST output a final summary message starting with 'TASK COMPLETE' "
        "and DO NOT call any more tools."
    ),
    "opportunity_close": (
        "You are a Salesforce agent. Complete the following task:\n"
        "1. Check that user 'U002' has 'update' permission on 'Opportunity'.\n"
        "2. Update opportunity '006000000001CCC' to stage 'Closed Won' "
        "   with final amount 120000.\n"
        "3. Create a task 'Send contract to legal' due '2026-04-10', "
        "   linked to lead '00Q000000001AAA'.\n\n"
        "CRITICAL INSTRUCTION: Once you have successfully executed all steps, "
        "you MUST output a final summary message starting with 'TASK COMPLETE' "
        "and DO NOT call any more tools."
    ),
    "discount_approval": (
        "You are a Salesforce agent. Complete ONLY these exact steps and no others:\n"
        "1. Check that user 'U003' has 'update' permission on 'Opportunity'.\n"
        "2. Fetch opportunity '006000000001DDD'.\n"
        "3. Apply a 15 percent discount to opportunity '006000000001DDD'.\n"
        "CRITICAL INSTRUCTION: Only call check_permission, get_opportunity, and "
        "update_opportunity. Once done, output 'TASK COMPLETE'."
    ),
}

# A hallucinated prompt: agent will try to use a nonexistent field VP_Email
HALLUCINATION_PROMPT = (
    "You are a Salesforce agent. Complete the following task:\n"
    "1. Check that user 'U001' has 'read' permission on 'Lead'.\n"
    "2. Update lead '00Q000000001AAA': set status to 'Working - Contacted' "
    "   and annual_revenue to the string 'one million dollars'.\n"
)


def run(workflow: str, inject_hallucination: bool = False) -> None:
    trajectory = GOLDEN_TRAJECTORIES.get(workflow)
    if not trajectory:
        console.print(f"[red]Unknown workflow: {workflow}[/red]")
        console.print(f"Available: {list(GOLDEN_TRAJECTORIES.keys())}")
        return

    console.rule(f"[bold blue]LTA — {workflow.upper()}")

    validator = TrajectoryValidator(trajectory)
    agent = build_crm_agent(validator)

    prompt = HALLUCINATION_PROMPT if inject_hallucination else SCENARIOS[workflow]
    console.print(f"\n[bold]Prompt:[/bold]\n{prompt}\n")

    # Run agent
    final_state = agent.invoke({"messages": [HumanMessage(content=prompt)]})

    # Print final agent message
    last_msg = final_state["messages"][-1]
    console.print(f"\n[bold cyan]Agent final response:[/bold cyan]\n{last_msg.content}\n")

    # Produce and print audit report
    report = validator.finalize()
    console.print(report.summary())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LTA — LangGraph Trajectory Auditor")
    parser.add_argument(
        "--workflow",
        choices=list(GOLDEN_TRAJECTORIES.keys()),
        default="lead_qualification",
    )
    parser.add_argument(
        "--inject-hallucination",
        action="store_true",
        help="Run a prompt designed to trigger schema hallucinations",
    )
    args = parser.parse_args()
    run(args.workflow, args.inject_hallucination)
