from __future__ import annotations

from app.agents import run_with_optional_agent
from app.config import Settings
from app.models.domain import NormalizedLead, NormalizedLeadBatch
from app.models.inputs import WorkflowInput
from app.tools.crm_tools import read_prompt
from app.tools.scoring_tools import normalized_note_tokens


def _fallback_intake(payload: WorkflowInput) -> NormalizedLeadBatch:
    normalized = []
    for lead in payload.leads:
        missing_fields = [
            field
            for field in ("email", "title", "industry", "employee_count", "annual_revenue_band", "country")
            if getattr(lead, field) in (None, "", [])
        ]
        data_quality_flags = []
        if not lead.notes:
            data_quality_flags.append("missing_notes")
        if lead.email is None:
            data_quality_flags.append("missing_email")
        if lead.employee_count is None:
            data_quality_flags.append("missing_employee_count")

        normalized.append(
            NormalizedLead(
                **lead.model_dump(),
                data_quality_flags=data_quality_flags,
                missing_fields=missing_fields,
                normalized_notes=normalized_note_tokens(lead.notes),
            )
        )
    return NormalizedLeadBatch(leads=normalized)


def run_intake(payload: WorkflowInput, settings: Settings) -> NormalizedLeadBatch:
    return run_with_optional_agent(
        settings=settings,
        name="Intake Agent",
        instructions=read_prompt(settings.prompt_dir / "intake.md"),
        output_schema=NormalizedLeadBatch,
        payload=payload,
        fallback=_fallback_intake,
    )

