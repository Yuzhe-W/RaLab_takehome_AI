from __future__ import annotations

from pydantic import Field

from app.models.domain import LeadDecision
from app.models.inputs import StrictModel


class ReviewResult(StrictModel):
    approved: bool
    issues: list[str] = Field(default_factory=list)
    repair_instructions: list[str] = Field(default_factory=list)


class WorkflowOutput(StrictModel):
    run_id: str
    summary: str
    decisions: list[LeadDecision]
    global_recommendations: list[str] = Field(default_factory=list)
    review: ReviewResult


class PersistedRunResult(StrictModel):
    output: WorkflowOutput
    json_path: str
    markdown_path: str

