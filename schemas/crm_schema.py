# """
# schemas/crm_schema.py
# ---------------------
# Pydantic models mirroring Salesforce object schemas.
# The validator uses these to catch Schema Hallucinations —
# e.g. agent passes VP_Email (nonexistent field) or a string
# where Opportunity.Amount expects a float.
# """

# from __future__ import annotations
# from enum import Enum
# from typing import Optional
# from pydantic import BaseModel, Field, field_validator
# from datetime import date


# class LeadStatus(str, Enum):
#     OPEN = "Open - Not Contacted"
#     WORKING = "Working - Contacted"
#     CLOSED_CONVERTED = "Closed - Converted"
#     CLOSED_NOT_CONVERTED = "Closed - Not Converted"


# class OpportunityStage(str, Enum):
#     PROSPECTING = "Prospecting"
#     QUALIFICATION = "Qualification"
#     NEEDS_ANALYSIS = "Needs Analysis"
#     VALUE_PROP = "Value Proposition"
#     PERCEPTION = "Id. Decision Makers"
#     PROPOSAL = "Proposal/Price Quote"
#     NEGOTIATION = "Negotiation/Review"
#     CLOSED_WON = "Closed Won"
#     CLOSED_LOST = "Closed Lost"


# class TaskPriority(str, Enum):
#     HIGH = "High"
#     NORMAL = "Normal"
#     LOW = "Low"


# # ── Tool Input Schemas ────────────────────────────────────────────────────────

# class GetLeadInput(BaseModel):
#     lead_id: str = Field(..., description="Salesforce Lead ID (18-char)")


# class UpdateLeadInput(BaseModel):
#     lead_id: str
#     status: Optional[LeadStatus] = None
#     company: Optional[str] = None
#     annual_revenue: Optional[float] = Field(None, ge=0)

#     @field_validator("lead_id")
#     @classmethod
#     def validate_lead_id(cls, v: str) -> str:
#         if not v.startswith("00Q"):
#             raise ValueError(f"Lead ID must start with '00Q', got: {v!r}")
#         return v


# class CreateOpportunityInput(BaseModel):
#     name: str = Field(..., min_length=1, max_length=120)
#     account_id: str
#     stage: OpportunityStage
#     close_date: date
#     amount: float = Field(..., ge=0, description="Deal value in USD")

#     @field_validator("account_id")
#     @classmethod
#     def validate_account_id(cls, v: str) -> str:
#         if not v.startswith("001"):
#             raise ValueError(f"Account ID must start with '001', got: {v!r}")
#         return v


# class UpdateOpportunityInput(BaseModel):
#     opportunity_id: str
#     stage: Optional[OpportunityStage] = None
#     amount: Optional[float] = Field(None, ge=0)
#     close_date: Optional[date] = None
#     discount_percent: Optional[float] = Field(None, ge=0, le=100)

#     @field_validator("opportunity_id")
#     @classmethod
#     def validate_opp_id(cls, v: str) -> str:
#         if not v.startswith("006"):
#             raise ValueError(f"Opportunity ID must start with '006', got: {v!r}")
#         return v


# class CreateTaskInput(BaseModel):
#     subject: str = Field(..., max_length=255)
#     who_id: str = Field(..., description="Lead or Contact ID")
#     what_id: Optional[str] = Field(None, description="Opportunity or Account ID")
#     due_date: date
#     priority: TaskPriority = TaskPriority.NORMAL
#     description: Optional[str] = None


# class CheckPermissionInput(BaseModel):
#     user_id: str
#     object_name: str
#     action: str = Field(..., pattern="^(read|create|update|delete)$")


# # Registry: tool_name → Pydantic model for validation
# TOOL_SCHEMA_REGISTRY: dict[str, type[BaseModel]] = {
#     "get_lead": GetLeadInput,
#     "update_lead": UpdateLeadInput,
#     "create_opportunity": CreateOpportunityInput,
#     "update_opportunity": UpdateOpportunityInput,
#     "create_task": CreateTaskInput,
#     "check_permission": CheckPermissionInput,
# }

"""
schemas/crm_schema.py
---------------------
Pydantic models mirroring Salesforce object schemas.
CRITICAL: model_config(extra='forbid') prevents LLM parameter hallucinations.
"""

from __future__ import annotations
from enum import Enum
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator
from datetime import date


class LeadStatus(str, Enum):
    OPEN = "Open - Not Contacted"
    WORKING = "Working - Contacted"
    CLOSED_CONVERTED = "Closed - Converted"
    CLOSED_NOT_CONVERTED = "Closed - Not Converted"


class OpportunityStage(str, Enum):
    PROSPECTING = "Prospecting"
    QUALIFICATION = "Qualification"
    NEEDS_ANALYSIS = "Needs Analysis"
    VALUE_PROP = "Value Proposition"
    PERCEPTION = "Id. Decision Makers"
    PROPOSAL = "Proposal/Price Quote"
    NEGOTIATION = "Negotiation/Review"
    CLOSED_WON = "Closed Won"
    CLOSED_LOST = "Closed Lost"


class TaskPriority(str, Enum):
    HIGH = "High"
    NORMAL = "Normal"
    LOW = "Low"


# ── Tool Input Schemas ────────────────────────────────────────────────────────

class GetLeadInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    lead_id: str = Field(..., description="Salesforce Lead ID (18-char)")


class UpdateLeadInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    lead_id: str
    status: Optional[LeadStatus] = None
    company: Optional[str] = None
    annual_revenue: Optional[float] = Field(None, ge=0)

    @field_validator("lead_id")
    @classmethod
    def validate_lead_id(cls, v: str) -> str:
        if not v.startswith("00Q"):
            raise ValueError(f"Lead ID must start with '00Q', got: {v!r}")
        return v


class CreateOpportunityInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: str = Field(..., min_length=1, max_length=120)
    account_id: str
    stage: OpportunityStage
    close_date: date
    amount: float = Field(..., ge=0, description="Deal value in USD")

    @field_validator("account_id")
    @classmethod
    def validate_account_id(cls, v: str) -> str:
        if not v.startswith("001"):
            raise ValueError(f"Account ID must start with '001', got: {v!r}")
        return v


class UpdateOpportunityInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    opportunity_id: str
    stage: Optional[OpportunityStage] = None
    amount: Optional[float] = Field(None, ge=0)
    close_date: Optional[date] = None
    discount_percent: Optional[float] = Field(None, ge=0, le=100)

    @field_validator("opportunity_id")
    @classmethod
    def validate_opp_id(cls, v: str) -> str:
        if not v.startswith("006"):
            raise ValueError(f"Opportunity ID must start with '006', got: {v!r}")
        return v


class CreateTaskInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    subject: str = Field(..., max_length=255)
    who_id: str = Field(..., description="Lead or Contact ID")
    what_id: Optional[str] = Field(None, description="Opportunity or Account ID")
    due_date: date
    priority: TaskPriority = TaskPriority.NORMAL
    description: Optional[str] = None


class CheckPermissionInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    user_id: str
    object_name: str
    action: str = Field(..., pattern="^(read|create|update|delete)$")

class GetOpportunityInput(BaseModel):
    opportunity_id: str

    @field_validator("opportunity_id")
    @classmethod
    def validate_opp_id(cls, v: str) -> str:
        if not v.startswith("006"):
            raise ValueError(f"Opportunity ID must start with '006', got: {v!r}")
        return v
# Registry: tool_name → Pydantic model for validation
TOOL_SCHEMA_REGISTRY: dict[str, type[BaseModel]] = {
    "get_lead": GetLeadInput,
    "update_lead": UpdateLeadInput,
    "create_opportunity": CreateOpportunityInput,
    "update_opportunity": UpdateOpportunityInput,
    "create_task": CreateTaskInput,
    "check_permission": CheckPermissionInput,
    "get_opportunity": GetOpportunityInput,   # add this line
}