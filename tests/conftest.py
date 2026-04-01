"""
tests/conftest.py
-----------------
Shared fixtures for all LTA tests.
All fixtures are offline — no Claude API or Mock-CRM required.
"""

import pytest
from core.events import TrajectoryEvent
from validator.trajectory_validator import TrajectoryValidator
from golden_trajectories.trajectories import GOLDEN_TRAJECTORIES


@pytest.fixture
def lead_qualification_trajectory():
    return GOLDEN_TRAJECTORIES["lead_qualification"]


@pytest.fixture
def opportunity_close_trajectory():
    return GOLDEN_TRAJECTORIES["opportunity_close"]


@pytest.fixture
def discount_approval_trajectory():
    return GOLDEN_TRAJECTORIES["discount_approval"]


@pytest.fixture
def lead_validator(lead_qualification_trajectory):
    return TrajectoryValidator(lead_qualification_trajectory)


@pytest.fixture
def opp_validator(opportunity_close_trajectory):
    return TrajectoryValidator(opportunity_close_trajectory)


def make_event(tool_name: str, params: dict, step: int = 0) -> TrajectoryEvent:
    return TrajectoryEvent(
        node_id=tool_name,
        tool_name=tool_name,
        input_params=params,
        step_index=step,
    )


@pytest.fixture
def valid_lead_sequence():
    """
    A complete, correct lead_qualification tool-call sequence.
    Used as a baseline in multiple tests.
    """
    return [
        ("check_permission", {"user_id": "U001", "object_name": "Lead", "action": "update"}),
        ("get_lead",         {"lead_id": "00Q000000001AAA"}),
        ("update_lead",      {"lead_id": "00Q000000001AAA", "status": "Working - Contacted"}),
        ("create_opportunity", {
            "name": "Acme Corp Q3 Deal",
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
    ]
