from __future__ import annotations

from app.agents import run_with_optional_agent
from app.config import Settings
from app.models.domain import ClassificationBatch, NormalizedLeadBatch
from app.tools.crm_tools import read_prompt
from app.tools.scoring_tools import infer_fit


def _fallback_classification(payload: NormalizedLeadBatch) -> ClassificationBatch:
    return ClassificationBatch(results=[infer_fit(lead) for lead in payload.leads])


def run_classification(payload: NormalizedLeadBatch, settings: Settings) -> ClassificationBatch:
    return run_with_optional_agent(
        settings=settings,
        name="Classification Agent",
        instructions=read_prompt(settings.prompt_dir / "classifier.md"),
        output_schema=ClassificationBatch,
        payload=payload,
        fallback=_fallback_classification,
    )

