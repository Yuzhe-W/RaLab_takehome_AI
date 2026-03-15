from __future__ import annotations

from app.agents import run_with_optional_agent
from app.config import Settings
from app.models.outputs import ReviewResult, WorkflowOutput
from app.tools.crm_tools import read_prompt


def _fallback_review(payload: WorkflowOutput) -> ReviewResult:
    issues: list[str] = []
    repair_instructions: list[str] = []

    for decision in payload.decisions:
        if not decision.actions:
            issues.append(f"{decision.lead_id} has no recommended actions.")
            repair_instructions.append(f"Add at least one concrete action for {decision.lead_id}.")
        if decision.status == "pursue_now" and decision.fit.urgency_score < 50:
            issues.append(f"{decision.lead_id} is marked pursue_now without enough urgency.")
            repair_instructions.append(f"Reconsider status or strengthen the urgency rationale for {decision.lead_id}.")
        if decision.status == "needs_data" and not decision.enrichment.missing_context:
            issues.append(f"{decision.lead_id} is marked needs_data without missing-context evidence.")
            repair_instructions.append(f"Either add missing context evidence or revise the status for {decision.lead_id}.")

    if not payload.global_recommendations:
        issues.append("Global recommendations are empty.")
        repair_instructions.append("Add at least one portfolio-level recommendation.")

    return ReviewResult(
        approved=not issues,
        issues=issues,
        repair_instructions=repair_instructions,
    )


def run_review(payload: WorkflowOutput, settings: Settings) -> ReviewResult:
    return run_with_optional_agent(
        settings=settings,
        name="Reviewer Agent",
        instructions=read_prompt(settings.prompt_dir / "reviewer.md"),
        output_schema=ReviewResult,
        payload=payload,
        fallback=_fallback_review,
    )
