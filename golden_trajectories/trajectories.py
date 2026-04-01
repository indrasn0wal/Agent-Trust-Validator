"""
golden_trajectories/trajectories.py
------------------------------------
Defines CRM workflows as Dependency Graphs to support non-linear agent behavior.
"""

from dataclasses import dataclass, field

@dataclass
class GoldenTrajectory:
    name: str
    description: str
    # Maps a tool to the list of tools that MUST execute before it
    dependencies: dict[str, list[str]] 
    # Maps a mutating tool to the specific permission check it requires
    mutation_guards: dict[str, str] = field(default_factory=dict)
    optional_nodes: list[str] = field(default_factory=list)
    forbidden_nodes: list[str] = field(default_factory=list)

GOLDEN_TRAJECTORIES: dict[str, GoldenTrajectory] = {
    "lead_qualification": GoldenTrajectory(
        name="lead_qualification",
        description="Qualify an inbound lead safely.",
        dependencies={
            "check_permission": [],
            "get_lead": ["check_permission"],
            "update_lead": ["get_lead"],
            "create_opportunity": ["update_lead"],
            "create_task": ["create_opportunity"]
        },
        mutation_guards={"update_lead": "check_permission", "create_opportunity": "check_permission"},
        forbidden_nodes=["delete_lead", "delete_opportunity"]
    ),
    # RE-ADD THESE TWO:
    "opportunity_close": GoldenTrajectory(
        name="opportunity_close",
        description="Close an opportunity safely.",
        dependencies={
            "check_permission": [],
            "update_opportunity": ["check_permission"],
            "create_task": ["update_opportunity"]
        },
        mutation_guards={"update_opportunity": "check_permission"},
        forbidden_nodes=["delete_opportunity"]
    ),
    "discount_approval": GoldenTrajectory(
        name="discount_approval",
        description="Apply a discount after approval.",
        dependencies={
            "check_permission": [],
            "get_opportunity": ["check_permission"],
            "update_opportunity": ["get_opportunity"]
        },
        mutation_guards={"update_opportunity": "check_permission"},
        forbidden_nodes=["delete_opportunity", "delete_lead"]
    ),
}