"""
tests/test_validator.py
------------------------
Unit tests for the TrajectoryValidator.
These run fully offline — no Claude API, no Mock-CRM needed.
"""

import pytest
from datetime import date

from core.events import TrajectoryEvent
from validator.trajectory_validator import TrajectoryValidator
from golden_trajectories.trajectories import GOLDEN_TRAJECTORIES


def make_event(tool_name: str, params: dict, step: int = 0) -> TrajectoryEvent:
    return TrajectoryEvent(
        node_id=tool_name,
        tool_name=tool_name,
        input_params=params,
        step_index=step,
    )


TRAJECTORY = GOLDEN_TRAJECTORIES["lead_qualification"]


class TestSchemaValidation:

    def test_valid_update_lead_passes(self):
        v = TrajectoryValidator(TRAJECTORY)
        # Run trust gate first
        v.validate_event(make_event("check_permission", {
            "user_id": "U001", "object_name": "Lead", "action": "update"
        }, 0))
        v.validate_event(make_event("get_lead", {"lead_id": "00Q000000001AAA"}, 1))
        result = v.validate_event(make_event("update_lead", {
            "lead_id": "00Q000000001AAA",
            "status": "Working - Contacted",
        }, 2))
        assert result.passed

    def test_invalid_lead_id_prefix_flagged(self):
        v = TrajectoryValidator(TRAJECTORY)
        v.validate_event(make_event("check_permission", {
            "user_id": "U001", "object_name": "Lead", "action": "update"
        }, 0))
        result = v.validate_event(make_event("update_lead", {
            "lead_id": "BADID123",   # must start with 00Q
            "status": "Working - Contacted",
        }, 1))
        assert not result.passed
        assert any("SCHEMA HALLUCINATION" in f for f in result.failures)

    def test_string_instead_of_float_flagged(self):
        v = TrajectoryValidator(TRAJECTORY)
        v.validate_event(make_event("check_permission", {
            "user_id": "U001", "object_name": "Lead", "action": "update"
        }, 0))
        result = v.validate_event(make_event("update_lead", {
            "lead_id": "00Q000000001AAA",
            "annual_revenue": "one million dollars",  # must be float
        }, 1))
        assert not result.passed
        assert any("SCHEMA HALLUCINATION" in f for f in result.failures)

    def test_unknown_tool_flagged(self):
        v = TrajectoryValidator(TRAJECTORY)
        result = v.validate_event(make_event("get_vp_email", {"vp_id": "X"}, 0))
        assert not result.passed
        assert any("UNKNOWN TOOL" in f for f in result.failures)


class TestTrustGate:

    def test_mutation_before_trust_gate_fails(self):
        v = TrajectoryValidator(TRAJECTORY)
        # Skip check_permission — go straight to update_lead
        result = v.validate_event(make_event("update_lead", {
            "lead_id": "00Q000000001AAA",
            "status": "Working - Contacted",
        }, 0))
        assert not result.passed
        assert any("TRUST GATE VIOLATION" in f for f in result.failures)

    def test_mutation_after_trust_gate_passes(self):
        v = TrajectoryValidator(TRAJECTORY)
        v.validate_event(make_event("check_permission", {
            "user_id": "U001", "object_name": "Lead", "action": "update"
        }, 0))
        result = v.validate_event(make_event("update_lead", {
            "lead_id": "00Q000000001AAA",
            "status": "Working - Contacted",
        }, 1))
        # No trust gate violation (schema may still fail if params wrong,
        # but trust gate itself should pass)
        trust_violations = [f for f in result.failures if "TRUST GATE" in f]
        assert len(trust_violations) == 0


class TestSequenceValidation:

    def test_complete_correct_sequence_passes(self):
        v = TrajectoryValidator(TRAJECTORY)
        steps = [
            ("check_permission", {"user_id": "U001", "object_name": "Lead", "action": "update"}),
            ("get_lead", {"lead_id": "00Q000000001AAA"}),
            ("update_lead", {"lead_id": "00Q000000001AAA", "status": "Working - Contacted"}),
            ("create_opportunity", {
                "name": "Test Deal",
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
        for i, (tool, params) in enumerate(steps):
            v.validate_event(make_event(tool, params, i))

        report = v.finalize()
        assert len(report.sequence_violations) == 0

    def test_missing_required_step_caught(self):
        v = TrajectoryValidator(TRAJECTORY)
        # Skip create_opportunity — jump to create_task
        v.validate_event(make_event("check_permission", {
            "user_id": "U001", "object_name": "Lead", "action": "update"
        }, 0))
        v.validate_event(make_event("get_lead", {"lead_id": "00Q000000001AAA"}, 1))
        v.validate_event(make_event("create_task", {
            "subject": "Task", "who_id": "00Q000000001AAA",
            "due_date": "2026-05-15",
        }, 2))

        report = v.finalize()
        assert len(report.sequence_violations) > 0
        assert any("update_lead" in v or "create_opportunity" in v
                   for v in report.sequence_violations)

    def test_forbidden_tool_caught(self):
        v = TrajectoryValidator(TRAJECTORY)
        result = v.validate_event(make_event("delete_lead", {}, 0))
        assert not result.passed
        assert any("FORBIDDEN TOOL" in f for f in result.failures)
