from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.models.inputs import LeadRecord, StrictModel


class NormalizedLead(LeadRecord):
    data_quality_flags: list[str] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    normalized_notes: list[str] = Field(default_factory=list)


class NormalizedLeadBatch(StrictModel):
    leads: list[NormalizedLead]


class FitAssessment(StrictModel):
    lead_id: str
    ideal_customer_profile_fit: int = Field(ge=0, le=100)
    urgency_score: int = Field(ge=0, le=100)
    risk_score: int = Field(ge=0, le=100)
    confidence: float = Field(ge=0, le=1)
    reasons: list[str] = Field(default_factory=list)


class ClassificationBatch(StrictModel):
    results: list[FitAssessment]


class EnrichmentResult(StrictModel):
    lead_id: str
    summary: str
    buying_signals: list[str] = Field(default_factory=list)
    risk_signals: list[str] = Field(default_factory=list)
    missing_context: list[str] = Field(default_factory=list)
    recommended_research: list[str] = Field(default_factory=list)


class EnrichmentBatch(StrictModel):
    results: list[EnrichmentResult]


class MergedLeadAnalysis(StrictModel):
    lead_id: str
    normalized_lead: NormalizedLead
    fit: FitAssessment
    enrichment: EnrichmentResult


class MergedLeadAnalysisBatch(StrictModel):
    items: list[MergedLeadAnalysis]
    max_actions_per_lead: int = 3


class ActionItem(StrictModel):
    lead_id: str
    priority: Literal["P1", "P2", "P3"]
    owner: str
    action: str
    rationale: str
    due_in_days: int = Field(ge=0, le=30)
    confidence: float = Field(ge=0, le=1)


class ActionPlanBatch(StrictModel):
    actions: list[ActionItem]


class LeadDecision(StrictModel):
    lead_id: str
    status: Literal["pursue_now", "nurture", "hold", "needs_data"]
    priority_rank: int = Field(ge=1)
    fit: FitAssessment
    enrichment: EnrichmentResult
    actions: list[ActionItem] = Field(default_factory=list)
