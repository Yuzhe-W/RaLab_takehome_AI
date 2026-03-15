from __future__ import annotations

from app.agents import run_with_optional_agent
from app.config import Settings
from app.models.domain import EnrichmentBatch, EnrichmentResult, NormalizedLeadBatch
from app.tools.crm_tools import read_prompt
from app.tools.scoring_tools import BUYING_KEYWORDS, RISK_KEYWORDS, extract_signals


def _fallback_enrichment(payload: NormalizedLeadBatch) -> EnrichmentBatch:
    results = []
    for lead in payload.leads:
        buying_signals = extract_signals(lead.normalized_notes, BUYING_KEYWORDS)
        risk_signals = extract_signals(lead.normalized_notes, RISK_KEYWORDS)
        missing_context = list(lead.missing_fields)
        if not lead.notes:
            missing_context.append("notes")

        recommended_research = []
        if lead.industry is None:
            recommended_research.append("Confirm target industry and use case.")
        if lead.employee_count is None:
            recommended_research.append("Confirm company size before routing.")
        if not lead.notes:
            recommended_research.append("Capture discovery notes from the first response.")

        results.append(
            EnrichmentResult(
                lead_id=lead.lead_id,
                summary=(
                    f"{lead.company_name} came from {lead.source} with "
                    f"{len(buying_signals)} buying signal(s) and {len(risk_signals)} risk signal(s)."
                ),
                buying_signals=buying_signals,
                risk_signals=risk_signals,
                missing_context=missing_context,
                recommended_research=recommended_research,
            )
        )
    return EnrichmentBatch(results=results)


def run_enrichment(payload: NormalizedLeadBatch, settings: Settings) -> EnrichmentBatch:
    return run_with_optional_agent(
        settings=settings,
        name="Enrichment Agent",
        instructions=read_prompt(settings.prompt_dir / "enricher.md"),
        output_schema=EnrichmentBatch,
        payload=payload,
        fallback=_fallback_enrichment,
    )

