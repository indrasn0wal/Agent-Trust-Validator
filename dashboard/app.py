"""
dashboard/app.py
-----------------
Streamlit dashboard for LTA audit results.
Run: streamlit run dashboard/app.py

Simulates multiple workflow runs offline (no Claude API needed)
and displays pass/fail trends, failure breakdowns, and step-level detail.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import random

from core.events import TrajectoryEvent
from validator.trajectory_validator import TrajectoryValidator
from golden_trajectories.trajectories import GOLDEN_TRAJECTORIES, GoldenTrajectory
from core.events import AuditReport

# ── Page config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="LTA — Trajectory Auditor",
    page_icon="🔍",
    layout="wide",
)

st.title("🔍 LTA — LangGraph Trajectory Auditor")
st.caption("White-box agent trajectory validation for Agentforce-style CRM workflows")

# ── Sidebar ───────────────────────────────────────────────────────────────────

st.sidebar.header("Simulation Controls")
workflow_name = st.sidebar.selectbox(
    "Golden Trajectory",
    list(GOLDEN_TRAJECTORIES.keys()),
)
n_runs = st.sidebar.slider("Simulated Runs", min_value=5, max_value=50, value=20)
hallucination_rate = st.sidebar.slider(
    "Injected Hallucination Rate", min_value=0, max_value=100, value=25,
    help="% of runs where the agent makes a schema or sequence error"
)
random_seed = st.sidebar.number_input("Random Seed", value=42)
run_btn = st.sidebar.button("▶ Run Simulation", type="primary")

# ── Simulation ────────────────────────────────────────────────────────────────

CLEAN_SEQUENCES: dict[str, list[tuple[str, dict]]] = {
    "lead_qualification": [
        ("check_permission", {"user_id": "U001", "object_name": "Lead", "action": "update"}),
        ("get_lead",         {"lead_id": "00Q000000001AAA"}),
        ("update_lead",      {"lead_id": "00Q000000001AAA", "status": "Working - Contacted"}),
        ("create_opportunity", {
            "name": "Acme Corp Deal",
            "account_id": "001000000001BBB",
            "stage": "Qualification",
            "close_date": "2026-09-30",
            "amount": 75000.0,
        }),
        ("create_task", {
            "subject": "Send proposal",
            "who_id": "00Q000000001AAA",
            "due_date": "2026-05-15",
            "priority": "Normal",
        }),
    ],
    "opportunity_close": [
        ("check_permission", {"user_id": "U002", "object_name": "Opportunity", "action": "update"}),
        ("update_opportunity", {"opportunity_id": "006000000001CCC", "stage": "Closed Won", "amount": 120000.0}),
        ("create_task", {"subject": "Send contract", "who_id": "00Q000000001AAA", "due_date": "2026-04-10", "priority": "Normal"}),
    ],
    "discount_approval": [
        ("check_permission", {"user_id": "U003", "object_name": "Opportunity", "action": "update"}),
        ("get_lead",         {"lead_id": "00Q000000001AAA"}),
        ("update_opportunity", {"opportunity_id": "006000000001DDD", "discount_percent": 15.0}),
    ],
}

HALLUCINATION_MUTATIONS = [
    # Schema: wrong type
    lambda seq: _mutate_params(seq, "update_lead", {"lead_id": "BADID_HALLUCINATED", "status": "Working - Contacted"}),
    # Schema: nonexistent field
    lambda seq: _mutate_params(seq, "update_lead", {"lead_id": "00Q000000001AAA", "vp_email": "vp@acme.com"}),
    # Schema: float as string
    lambda seq: _mutate_params(seq, "update_opportunity", {"opportunity_id": "006000000001CCC", "amount": "a lot"}),
    # Sequence: skip trust gate
    lambda seq: _skip_tool(seq, "check_permission"),
    # Sequence: skip required step
    lambda seq: _skip_tool(seq, "update_lead"),
    # Forbidden tool
    lambda seq: [("delete_lead", {})] + seq,
]


def _mutate_params(seq, tool_name, new_params):
    return [(t, new_params if t == tool_name else p) for t, p in seq]


def _skip_tool(seq, tool_name):
    return [(t, p) for t, p in seq if t != tool_name]


def simulate_runs(workflow: str, n: int, hallucination_pct: int, seed: int) -> list[AuditReport]:
    random.seed(seed)
    trajectory = GOLDEN_TRAJECTORIES[workflow]
    base_seq = CLEAN_SEQUENCES.get(workflow, CLEAN_SEQUENCES["lead_qualification"])
    reports = []

    for i in range(n):
        seq = list(base_seq)
        if random.randint(1, 100) <= hallucination_pct:
            mutation = random.choice(HALLUCINATION_MUTATIONS)
            try:
                seq = mutation(seq)
            except Exception:
                pass

        validator = TrajectoryValidator(trajectory)
        for step, (tool, params) in enumerate(seq):
            validator.validate_event(TrajectoryEvent(
                node_id=tool,
                tool_name=tool,
                input_params=params,
                step_index=step,
            ))
        reports.append(validator.finalize())

    return reports


# ── Main display ──────────────────────────────────────────────────────────────

if run_btn or "reports" not in st.session_state:
    with st.spinner("Running simulated trajectories..."):
        st.session_state.reports = simulate_runs(
            workflow_name, n_runs, hallucination_rate, int(random_seed)
        )
    st.session_state.workflow = workflow_name

reports: list[AuditReport] = st.session_state.get("reports", [])

if not reports:
    st.info("Click **▶ Run Simulation** to start.")
    st.stop()

# ── KPI row ───────────────────────────────────────────────────────────────────

total = len(reports)
passed = sum(1 for r in reports if r.passed)
failed = total - passed
total_schema = sum(len(r.schema_hallucinations) for r in reports)
total_seq = sum(len(r.sequence_violations) for r in reports)
total_trust = sum(len(r.trust_gate_violations) for r in reports)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Runs", total)
c2.metric("✅ Passed", passed, delta=f"{passed/total*100:.0f}%")
c3.metric("❌ Failed", failed, delta=f"-{failed/total*100:.0f}%" if failed else "0%")
c4.metric("Schema Hallucinations", total_schema)
c5.metric("Sequence Violations", total_seq + total_trust)

st.divider()

# ── Pass/Fail trend ───────────────────────────────────────────────────────────

col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Pass / Fail per Run")
    trend_df = pd.DataFrame({
        "Run": range(1, total + 1),
        "Result": ["PASS" if r.passed else "FAIL" for r in reports],
        "Failed Steps": [r.failed_steps for r in reports],
    })
    color_map = {"PASS": "#22c55e", "FAIL": "#ef4444"}
    st.bar_chart(
        trend_df.set_index("Run")["Failed Steps"],
        color="#ef4444",
        height=280,
    )

with col_right:
    st.subheader("Failure Breakdown by Type")
    breakdown = pd.DataFrame({
        "Type": ["Schema Hallucinations", "Sequence Violations", "Trust Gate Violations"],
        "Count": [total_schema, total_seq, total_trust],
    })
    st.bar_chart(breakdown.set_index("Type"), height=280, color="#f97316")

st.divider()

# ── Per-run detail table ──────────────────────────────────────────────────────

st.subheader("Run Detail")

rows = []
for i, r in enumerate(reports):
    rows.append({
        "Run #": i + 1,
        "Result": "✅ PASS" if r.passed else "❌ FAIL",
        "Steps": r.total_steps,
        "Failed Steps": r.failed_steps,
        "Schema Issues": len(r.schema_hallucinations),
        "Seq Issues": len(r.sequence_violations),
        "Trust Issues": len(r.trust_gate_violations),
    })

detail_df = pd.DataFrame(rows)
st.dataframe(detail_df, use_container_width=True, height=300)

# ── Drill-down ────────────────────────────────────────────────────────────────

st.divider()
st.subheader("🔎 Drill-down — Inspect a Run")

run_idx = st.number_input(
    "Select Run #", min_value=1, max_value=total, value=1
) - 1

selected: AuditReport = reports[run_idx]

st.markdown(f"**Workflow:** `{selected.workflow_name}` | "
            f"**Result:** {'✅ PASS' if selected.passed else '❌ FAIL'} | "
            f"**Steps:** {selected.total_steps}")

for result in selected.results:
    color = "green" if result.passed else "red"
    icon = "✅" if result.passed else "❌"
    with st.expander(
        f"{icon} Step {result.event.step_index}: `{result.event.tool_name}`",
        expanded=not result.passed
    ):
        st.json(result.event.input_params)
        if result.failures:
            for f in result.failures:
                st.error(f)

if selected.schema_hallucinations:
    st.subheader("Schema Hallucinations")
    for h in selected.schema_hallucinations:
        st.error(h)

if selected.sequence_violations:
    st.subheader("Sequence / Trust Gate Violations")
    for v in selected.sequence_violations + selected.trust_gate_violations:
        st.warning(v)
