"""
core/hooks.py
-------------
The state-hook decorator wraps each LangGraph tool-call node.
Intercepts, validates, and explicitly halts execution on critical trust violations.
"""

from __future__ import annotations
import functools
from typing import Any, Callable
from core.events import TrajectoryEvent
from validator.trajectory_validator import TrajectoryValidator


def audited_tool(
    validator: TrajectoryValidator,
    step_counter: list[int],
) -> Callable:
    def decorator(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def wrapper(*args, **kwargs) -> Any:
            event = TrajectoryEvent(
                node_id=fn.__name__,
                tool_name=fn.__name__,
                input_params=kwargs if kwargs else _args_to_kwargs(fn, args),
                step_index=step_counter[0],
            )
            step_counter[0] += 1

            result = validator.validate_event(event)
            _print_result(result)

            if not result.passed and any("FORBIDDEN" in f or "TRUST GATE" in f for f in result.failures):
                raise PermissionError(f"Security Block Triggered: {result.failures}")

            return fn(*args, **kwargs)
        return wrapper
    return decorator


def _args_to_kwargs(fn: Callable, args: tuple) -> dict:
    import inspect
    sig = inspect.signature(fn)
    params = list(sig.parameters.keys())
    return {params[i]: v for i, v in enumerate(args) if i < len(params)}


def _print_result(result) -> None:
    from rich.console import Console
    from rich.text import Text
    console = Console()
    color = "green" if result.passed else "red"
    console.print(Text(str(result), style=color))