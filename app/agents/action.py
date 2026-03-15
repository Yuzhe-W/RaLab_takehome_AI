from __future__ import annotations

from app.agents import run_with_optional_agent
from app.config import Settings
from app.models.domain import ActionItem, ActionPlanBatch, MergedLeadAnalysisBatch
from app.tools.crm_tools import read_prompt
from app.tools.scoring_tools import derive_status, owner_for_status, priority_for_status


def _fallback_actions(payload: MergedLeadAnalysisBatch) -> ActionPlanBatch:
    actions: list[ActionItem] = []
    for item in payload.items:
        status = derive_status(item)
        owner = owner_for_status(status)
        priority = priority_for_status(status)
        suggestions: list[tuple[str, str, int, float]] = []

        if status == "pursue_now":
            suggestions.extend(
                [
                    ("Schedule same-day outreach with the identified buyer.", "High fit and urgency justify immediate AE engagement.", 1, 0.87),
                    ("Prepare a tailored discovery agenda using the captured buying signals.", "Signals indicate an active evaluation motion.", 2, 0.81),
                ]
            )
        elif status == "nurture":
            suggestions.extend(
                [
                    ("Enroll the lead in a short nurture sequence tied to the stated use case.", "The account is viable but not urgent enough for immediate AE time.", 3, 0.74),
                    ("Queue a follow-up touchpoint for the next business week.", "Light follow-up keeps the account warm without over-investing.", 5, 0.69),
                ]
            )
        elif status == "needs_data":
            suggestions.extend(
                [
                    ("Fill in missing firmographic and contact fields before routing.", "Data gaps are preventing a clean qualification decision.", 1, 0.76),
                    ("Request or capture discovery notes from the next touchpoint.", "Additional context is needed to determine urgency.", 2, 0.72),
                ]
            )
        else:
            suggestions.extend(
                [
                    ("Move the lead to a low-touch hold queue and revisit if new activity appears.", "Current fit and urgency do not support active pursuit.", 7, 0.66),
                    ("Monitor for stronger buying signals or routing changes.", "New engagement may justify reclassification later.", 14, 0.61),
                ]
            )

        if item.enrichment.risk_signals:
            suggestions.append(
                (
                    "Address the surfaced risk signal in the next operator touchpoint.",
                    f"Observed risk signals: {', '.join(item.enrichment.risk_signals[:2])}.",
                    2,
                    0.70,
                )
            )

        for action, rationale, due_in_days, confidence in suggestions[: payload.max_actions_per_lead]:
            actions.append(
                ActionItem(
                    lead_id=item.lead_id,
                    priority=priority,
                    owner=owner,
                    action=action,
                    rationale=rationale,
                    due_in_days=due_in_days,
                    confidence=confidence,
                )
            )
    return ActionPlanBatch(actions=actions)


def run_actions(payload: MergedLeadAnalysisBatch, settings: Settings) -> ActionPlanBatch:
    return run_with_optional_agent(
        settings=settings,
        name="Action Agent",
        instructions=read_prompt(settings.prompt_dir / "action.md"),
        output_schema=ActionPlanBatch,
        payload=payload,
        fallback=_fallback_actions,
    )
