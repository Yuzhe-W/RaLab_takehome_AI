from __future__ import annotations

from typing import Any

from agno.workflow import StepInput, StepOutput

from app.agents.action import run_actions
from app.agents.classifier import run_classification
from app.agents.enricher import run_enrichment
from app.agents.intake import run_intake
from app.agents.reviewer import run_review
from app.config import Settings
from app.models.domain import (
    ActionItem,
    ActionPlanBatch,
    ClassificationBatch,
    EnrichmentBatch,
    LeadDecision,
    MergedLeadAnalysis,
    MergedLeadAnalysisBatch,
    NormalizedLeadBatch,
)
from app.models.inputs import WorkflowInput
from app.models.outputs import PersistedRunResult, ReviewResult, WorkflowOutput
from app.tools.artifact_tools import write_json_artifact, write_markdown_artifact
from app.tools.scoring_tools import derive_status, global_recommendations, rank_key, summarize_portfolio


def _get_content(previous_outputs: dict[str, StepOutput], name: str) -> Any:
    step_output = previous_outputs.get(name)
    if step_output is None:
        raise KeyError(f"Missing step output: {name}")
    return step_output.content


def intake_executor(step_input: StepInput, settings: Settings) -> StepOutput:
    payload = WorkflowInput.model_validate(step_input.input)
    step_input.additional_data["max_actions_per_lead"] = payload.max_actions_per_lead
    return StepOutput(content=run_intake(payload, settings))


def classification_executor(step_input: StepInput, settings: Settings) -> StepOutput:
    payload = NormalizedLeadBatch.model_validate(step_input.previous_step_content)
    return StepOutput(content=run_classification(payload, settings))


def enrichment_executor(step_input: StepInput, settings: Settings) -> StepOutput:
    payload = NormalizedLeadBatch.model_validate(step_input.previous_step_content)
    return StepOutput(content=run_enrichment(payload, settings))


def merge_results_fn(step_input: StepInput) -> StepOutput:
    previous_outputs = step_input.previous_step_outputs or {}
    workflow_input = WorkflowInput.model_validate(step_input.input)
    intake_payload = NormalizedLeadBatch.model_validate(_get_content(previous_outputs, "Intake Agent"))
    parallel_output = previous_outputs.get("Parallel Analysis")
    if parallel_output is None or not parallel_output.steps:
        raise ValueError("Parallel analysis results were not available.")

    branch_map = {step.step_name: step.content for step in parallel_output.steps}
    class_batch = ClassificationBatch.model_validate(branch_map["Classification Agent"])
    enrichment_batch = EnrichmentBatch.model_validate(branch_map["Enrichment Agent"])
    fit_by_id = {item.lead_id: item for item in class_batch.results}
    enrichment_by_id = {item.lead_id: item for item in enrichment_batch.results}

    merged_items = []
    for lead in intake_payload.leads:
        if lead.lead_id not in fit_by_id or lead.lead_id not in enrichment_by_id:
            raise ValueError(f"Missing specialist output for lead {lead.lead_id}.")
        merged_items.append(
            MergedLeadAnalysis(
                lead_id=lead.lead_id,
                normalized_lead=lead,
                fit=fit_by_id[lead.lead_id],
                enrichment=enrichment_by_id[lead.lead_id],
            )
        )

    return StepOutput(
        content=MergedLeadAnalysisBatch(
            items=merged_items,
            max_actions_per_lead=workflow_input.max_actions_per_lead,
        )
    )


def action_executor(step_input: StepInput, settings: Settings) -> StepOutput:
    payload = MergedLeadAnalysisBatch.model_validate(step_input.previous_step_content)
    return StepOutput(content=run_actions(payload, settings))


def assemble_output_fn(step_input: StepInput) -> StepOutput:
    previous_outputs = step_input.previous_step_outputs or {}
    workflow_input = WorkflowInput.model_validate(step_input.input)
    merged_batch = MergedLeadAnalysisBatch.model_validate(_get_content(previous_outputs, "Merge Analysis"))
    action_batch = ActionPlanBatch.model_validate(step_input.previous_step_content)

    actions_by_id: dict[str, list[ActionItem]] = {}
    for action in action_batch.actions:
        actions_by_id.setdefault(action.lead_id, []).append(action)

    statuses = {item.lead_id: derive_status(item) for item in merged_batch.items}
    ordered = sorted(merged_batch.items, key=lambda item: rank_key(statuses[item.lead_id], item.fit))
    decisions = [
        LeadDecision(
            lead_id=item.lead_id,
            status=statuses[item.lead_id],
            priority_rank=rank,
            fit=item.fit,
            enrichment=item.enrichment,
            actions=actions_by_id.get(item.lead_id, []),
        )
        for rank, item in enumerate(ordered, start=1)
    ]

    return StepOutput(
        content=WorkflowOutput(
            run_id=workflow_input.run_id,
            summary=summarize_portfolio(merged_batch.items, statuses),
            decisions=decisions,
            global_recommendations=global_recommendations(merged_batch.items),
            review=ReviewResult(approved=False, issues=["Draft pending review."], repair_instructions=[]),
        )
    )


def review_executor(step_input: StepInput, settings: Settings) -> StepOutput:
    payload = WorkflowOutput.model_validate(step_input.previous_step_content)
    review = run_review(payload, settings)
    additional_data = step_input.additional_data
    if additional_data.get("simulate_reviewer_reject_once") and not additional_data.get("review_rejection_injected"):
        additional_data["review_rejection_injected"] = True
        review = ReviewResult(
            approved=False,
            issues=review.issues + ["Injected reviewer rejection for repair-path testing."],
            repair_instructions=review.repair_instructions + ["Repair the draft and run review again."],
        )
    return StepOutput(content=review)


def review_is_approved(step_input: StepInput) -> bool:
    review = ReviewResult.model_validate(step_input.previous_step_content)
    return review.approved


def repair_output_fn(step_input: StepInput) -> StepOutput:
    previous_outputs = step_input.previous_step_outputs or {}
    draft = WorkflowOutput.model_validate(_get_content(previous_outputs, "Assemble Output"))
    review = ReviewResult.model_validate(_get_content(previous_outputs, "Review Agent"))
    additional_data = step_input.additional_data
    additional_data["retry_count"] = int(additional_data.get("retry_count", 0)) + 1

    repaired = draft.model_copy(deep=True)
    issues_blob = " ".join(review.issues).lower()

    if not repaired.global_recommendations:
        repaired.global_recommendations.append("Add one portfolio-level recommendation before final approval.")

    for decision in repaired.decisions:
        if not decision.actions:
            decision.actions.append(
                ActionItem(
                    lead_id=decision.lead_id,
                    priority="P2",
                    owner="RevOps",
                    action="Manually review the account and add a next-step recommendation.",
                    rationale="Repair path added a missing action so the output is operationally complete.",
                    due_in_days=1,
                    confidence=0.62,
                )
            )
        if decision.status == "pursue_now" and decision.fit.urgency_score < 50:
            decision.status = "nurture"
        if decision.status == "needs_data" and not decision.enrichment.missing_context:
            decision.enrichment.missing_context.append("qualification_context")

    if "injected reviewer rejection" in issues_blob:
        repaired.global_recommendations.append("Repair loop executed successfully after reviewer rejection.")

    repaired.review = ReviewResult(approved=False, issues=["Draft repaired and pending re-review."], repair_instructions=[])
    return StepOutput(content=repaired)


def fail_workflow_fn(step_input: StepInput) -> StepOutput:
    review = ReviewResult.model_validate(step_input.previous_step_content)
    raise RuntimeError("Review rejected after repair: " + "; ".join(review.issues))


def persist_artifacts_fn(step_input: StepInput, settings: Settings) -> StepOutput:
    previous_outputs = step_input.previous_step_outputs or {}
    output_name = "Repair Draft" if "Repair Draft" in previous_outputs else "Assemble Output"
    review_name = "Re-Review" if "Re-Review" in previous_outputs else "Review Agent"

    output = WorkflowOutput.model_validate(_get_content(previous_outputs, output_name))
    review = ReviewResult.model_validate(_get_content(previous_outputs, review_name))
    finalized = output.model_copy(update={"review": review})

    json_path = write_json_artifact(settings.json_output_path, finalized)
    markdown_path = write_markdown_artifact(settings.markdown_output_path, finalized)
    return StepOutput(
        content=PersistedRunResult(
            output=finalized,
            json_path=str(json_path),
            markdown_path=str(markdown_path),
        )
    )
