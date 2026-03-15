from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LeadRecord(StrictModel):
    lead_id: str
    company_name: str
    contact_name: str | None = None
    email: str | None = None
    title: str | None = None
    source: Literal["web_form", "event", "inbound_email", "referral", "other"]
    employee_count: int | None = Field(default=None, ge=1)
    industry: str | None = None
    annual_revenue_band: str | None = None
    country: str | None = None
    notes: list[str] = Field(default_factory=list)
    last_activity_at: datetime | None = None
    opportunity_stage: str | None = None
    amount: float | None = Field(default=None, ge=0)


class WorkflowInput(StrictModel):
    run_id: str
    batch_name: str
    leads: list[LeadRecord] = Field(min_length=1)
    operator_goal: str = "prioritize follow-up"
    max_actions_per_lead: int = Field(default=3, ge=1, le=5)

