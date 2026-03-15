from __future__ import annotations

from pydantic import Field

from app.models.domain import (
    ActionItem,
    EnrichmentResult,
    FitAssessment,
    NormalizedLead,
)
from app.models.inputs import StrictModel, WorkflowInput
from app.models.outputs import ReviewResult, WorkflowOutput


class WorkflowState(StrictModel):
    input: WorkflowInput
    normalized_leads: list[NormalizedLead] = Field(default_factory=list)
    classifications: list[FitAssessment] = Field(default_factory=list)
    enrichments: list[EnrichmentResult] = Field(default_factory=list)
    actions: list[ActionItem] = Field(default_factory=list)
    draft_output: WorkflowOutput | None = None
    review: ReviewResult | None = None
    retry_count: int = 0
