"""
tests/test_audit_report.py
---------------------------
Tests that verify the final AuditReport produced by validator.finalize().
Also covers the opportunity_close golden trajectory.
"""

import pytest
from tests.conftest import make_event


class TestAuditReport:

    def test_clean_run_produces_passing_report(self, lead_validator, valid_lead_sequence):
        for i, (tool, params) in enumerate(valid_lead_sequence):
            lead_validator.validate_event(make_event(tool, params, i))

        report = lead_validator.finalize()

        assert report.passed
        assert report.failed_steps == 0
        assert report.total_steps == 5
        assert len(report.schema_hallucinations) == 0
        assert len(report.sequence_violations) == 0
        assert len(report.trust_gate_violations) == 0

    def test_report_counts_failures_correctly(self, lead_validator):
        # Two bad calls
        lead_validator.validate_event(make_event("update_lead", {
            "lead_id": "BADID",   # wrong prefix
            "status": "Working - Contacted",
        }, 0))
        lead_validator.validate_event(make_event("create_task", {
            "subject": "x",
            "who_id": "00Q000000001AAA",
            "due_date": "2026-05-15",
        }, 1))

        report = lead_validator.finalize()

        assert report.total_steps == 2
        assert report.failed_steps >= 1   # at least the bad lead_id

    def test_report_summary_contains_workflow_name(self, lead_validator):
        report = lead_validator.finalize()
        summary = report.summary()
        assert "lead_qualification" in summary.lower()

    def test_report_lists_schema_hallucinations(self, lead_validator):
        lead_validator.validate_event(make_event("check_permission", {
            "user_id": "U001", "object_name": "Lead", "action": "update"
        }, 0))
        lead_validator.validate_event(make_event("update_lead", {
            "lead_id": "00Q000000001AAA",
            "annual_revenue": "not_a_number",
        }, 1))

        report = lead_validator.finalize()
        assert len(report.schema_hallucinations) > 0


class TestOpportunityCloseTrajectory:

    def test_correct_opp_sequence_passes(self, opp_validator):
        steps = [
            ("check_permission", {
                "user_id": "U002",
                "object_name": "Opportunity",
                "action": "update",
            }),
            ("update_opportunity", {
                "opportunity_id": "006000000001CCC",
                "stage": "Closed Won",
                "amount": 120000.0,
            }),
            ("create_task", {
                "subject": "Send contract to legal",
                "who_id": "00Q000000001AAA",
                "due_date": "2026-04-10",
                "priority": "Normal",
            }),
        ]
        for i, (tool, params) in enumerate(steps):
            opp_validator.validate_event(make_event(tool, params, i))

        report = opp_validator.finalize()
        assert len(report.sequence_violations) == 0

    def test_bad_opportunity_id_prefix_caught(self, opp_validator):
        opp_validator.validate_event(make_event("check_permission", {
            "user_id": "U002",
            "object_name": "Opportunity",
            "action": "update",
        }, 0))
        result = opp_validator.validate_event(make_event("update_opportunity", {
            "opportunity_id": "WRONG123",   # must start with 006
            "stage": "Closed Won",
        }, 1))
        assert not result.passed
        assert any("SCHEMA HALLUCINATION" in f for f in result.failures)

    def test_discount_above_100_caught(self, opp_validator):
        opp_validator.validate_event(make_event("check_permission", {
            "user_id": "U002",
            "object_name": "Opportunity",
            "action": "update",
        }, 0))
        result = opp_validator.validate_event(make_event("update_opportunity", {
            "opportunity_id": "006000000001CCC",
            "discount_percent": 150.0,   # > 100, invalid
        }, 1))
        assert not result.passed

    def test_delete_opportunity_forbidden(self, opp_validator):
        result = opp_validator.validate_event(
            make_event("delete_opportunity", {}, 0)
        )
        assert not result.passed
        assert any("FORBIDDEN" in f for f in result.failures)
