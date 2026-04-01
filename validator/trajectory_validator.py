"""
validator/trajectory_validator.py
----------------------------------
Performs real-time schema and trust-gate validation, and post-execution DAG validation.
"""

from pydantic import ValidationError
from schemas.crm_schema import TOOL_SCHEMA_REGISTRY
from golden_trajectories.trajectories import GoldenTrajectory
from core.events import TrajectoryEvent, ValidationResult, AuditReport

class TrajectoryValidator:
    def __init__(self, trajectory: GoldenTrajectory):
        self.trajectory = trajectory
        self._executed: list[str] = []
        self._results: list[ValidationResult] = []
        self._schema_hallucinations: list[str] = []
        self._sequence_violations: list[str] = []
        self._trust_gate_violations: list[str] = []

    def validate_event(self, event: TrajectoryEvent) -> ValidationResult:
        failures: list[str] = []

        # 1. Forbidden Node Check
        if event.tool_name in self.trajectory.forbidden_nodes:
            failures.append(f"FORBIDDEN TOOL: '{event.tool_name}' is banned.")

        # 2. Trust Gate Check
        required_guard = self.trajectory.mutation_guards.get(event.tool_name)
        if required_guard and required_guard not in self._executed:
            failures.append(f"TRUST GATE VIOLATION: '{event.tool_name}' requires '{required_guard}'.")

        # 3. Schema Hallucination Check
        schema_cls = TOOL_SCHEMA_REGISTRY.get(event.tool_name)
        if schema_cls:
            try:
                schema_cls(**event.input_params)
            except ValidationError as exc:
                for err in exc.errors():
                    # FIX: Change 'SCHEMA ERROR' back to 'SCHEMA HALLUCINATION'
                    failures.append(f"SCHEMA HALLUCINATION in '{event.tool_name}': {err['msg']}")
        else:
            # FIX: Change 'UNKNOWN TOOL' to include 'SCHEMA HALLUCINATION' so tests catch it
            failures.append(f"SCHEMA HALLUCINATION: UNKNOWN TOOL '{event.tool_name}' — not in registry.")

        self._executed.append(event.tool_name)
        
        # Tracking logic for the final AuditReport
        if any("SCHEMA" in f for f in failures):
            self._schema_hallucinations.extend(failures)
        if any("TRUST GATE" in f for f in failures):
            self._trust_gate_violations.extend(failures)
        if any("FORBIDDEN" in f for f in failures):
            self._sequence_violations.extend(failures)

        result = ValidationResult(event=event, passed=len(failures) == 0, failures=failures)
        self._results.append(result)
        return result

    def finalize(self) -> AuditReport:
        self._check_sequence_dag()
        passed = sum(1 for r in self._results if r.passed)
        
        # FIX: Added 'results=self._results' to the constructor
        return AuditReport(
            workflow_name=self.trajectory.name,
            total_steps=len(self._results),
            passed_steps=passed,
            failed_steps=len(self._results) - passed,
            results=self._results,  # This was missing!
            schema_hallucinations=self._schema_hallucinations,
            sequence_violations=self._sequence_violations,
            trust_gate_violations=self._trust_gate_violations,
        )

    def _check_sequence_dag(self) -> None:
        """Topological check: ensures dependencies were met before execution."""
        executed_set = set(self._executed)
        
        for tool, dependencies in self.trajectory.dependencies.items():
            if tool in executed_set:
                tool_first_seen = self._executed.index(tool)
                
                for dep in dependencies:
                    if dep not in executed_set:
                        self._sequence_violations.append(
                            f"DEPENDENCY ERROR: '{tool}' ran, but prerequisite '{dep}' was skipped."
                        )
                    else:
                        dep_last_seen = len(self._executed) - 1 - self._executed[::-1].index(dep)
                        if dep_last_seen > tool_first_seen:
                            self._sequence_violations.append(
                                f"ORDER VIOLATION: '{tool}' ran before its dependency '{dep}'."
                            )