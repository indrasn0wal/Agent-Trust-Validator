"""
core/events.py
--------------
Structured events emitted by the state-hook decorator on every
tool-call node. These feed the real-time validator.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class TrajectoryEvent:
    """
    Emitted BEFORE each tool call executes.
    The validator inspects this before the call reaches the Mock-CRM.
    """
    node_id: str                        # LangGraph node name
    tool_name: str                      # Registered tool name
    input_params: dict[str, Any]        # Raw params the agent supplied
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    step_index: int = 0                 # Position in execution sequence


@dataclass
class ValidationResult:
    """
    Result of validating a single TrajectoryEvent.
    """
    event: TrajectoryEvent
    passed: bool
    failures: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        status = "✅ PASS" if self.passed else "❌ FAIL"
        msg = f"[{status}] Step {self.event.step_index}: {self.event.tool_name}"
        if self.failures:
            msg += "\n  " + "\n  ".join(self.failures)
        return msg


@dataclass
class AuditReport:
    """
    Final report produced after a complete agent trajectory.
    """
    workflow_name: str
    total_steps: int
    passed_steps: int
    failed_steps: int
    results: list[ValidationResult]
    schema_hallucinations: list[str]
    sequence_violations: list[str]
    trust_gate_violations: list[str]

    @property
    def passed(self) -> bool:
        return self.failed_steps == 0

    def summary(self) -> str:
        lines = [
            f"\n{'='*60}",
            f"  LTA AUDIT REPORT — {self.workflow_name.upper()}",
            f"{'='*60}",
            f"  Total steps    : {self.total_steps}",
            f"  Passed         : {self.passed_steps}",
            f"  Failed         : {self.failed_steps}",
            f"  Overall result : {'✅ PASS' if self.passed else '❌ FAIL'}",
        ]
        if self.schema_hallucinations:
            lines.append("\n  Schema Hallucinations:")
            for h in self.schema_hallucinations:
                lines.append(f"    • {h}")
        if self.sequence_violations:
            lines.append("\n  Sequence Violations:")
            for v in self.sequence_violations:
                lines.append(f"    • {v}")
        if self.trust_gate_violations:
            lines.append("\n  Trust Gate Violations:")
            for t in self.trust_gate_violations:
                lines.append(f"    • {t}")
        lines.append("="*60)
        return "\n".join(lines)
