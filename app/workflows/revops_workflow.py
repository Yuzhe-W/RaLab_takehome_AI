from __future__ import annotations

from functools import partial

from agno.workflow import Condition, Parallel, Step, Workflow

from app.config import Settings
from app.models.inputs import WorkflowInput
from app.tools.observability import timed_step
from app.workflows.step_functions import (
    action_executor,
    assemble_output_fn,
    classification_executor,
    enrichment_executor,
    fail_workflow_fn,
    intake_executor,
    merge_results_fn,
    persist_artifacts_fn,
    repair_output_fn,
    review_executor,
    review_is_approved,
)


def build_workflow(settings: Settings) -> Workflow:
    persist_step = Step(
        name="Persist Artifacts",
        executor=timed_step("Persist Artifacts", partial(persist_artifacts_fn, settings=settings)),
        max_retries=0,
    )

    return Workflow(
        name="revops-prioritization-workflow",
        input_schema=WorkflowInput,
        steps=[
            Step(
                name="Intake Agent",
                executor=timed_step("Intake Agent", partial(intake_executor, settings=settings)),
                max_retries=0,
            ),
            Parallel(
                Step(
                    name="Classification Agent",
                    executor=timed_step("Classification Agent", partial(classification_executor, settings=settings)),
                    max_retries=0,
                ),
                Step(
                    name="Enrichment Agent",
                    executor=timed_step("Enrichment Agent", partial(enrichment_executor, settings=settings)),
                    max_retries=0,
                ),
                name="Parallel Analysis",
            ),
            Step(
                name="Merge Analysis",
                executor=timed_step("Merge Analysis", merge_results_fn),
                max_retries=0,
            ),
            Step(
                name="Action Agent",
                executor=timed_step("Action Agent", partial(action_executor, settings=settings)),
                max_retries=0,
            ),
            Step(
                name="Assemble Output",
                executor=timed_step("Assemble Output", assemble_output_fn),
                max_retries=0,
            ),
            Step(
                name="Review Agent",
                executor=timed_step("Review Agent", partial(review_executor, settings=settings)),
                max_retries=0,
            ),
            Condition(
                name="Review Gate",
                evaluator=review_is_approved,
                steps=[persist_step],
                else_steps=[
                    Step(
                        name="Repair Draft",
                        executor=timed_step("Repair Draft", repair_output_fn),
                        max_retries=0,
                    ),
                    Step(
                        name="Re-Review",
                        executor=timed_step("Re-Review", partial(review_executor, settings=settings)),
                        max_retries=0,
                    ),
                    Condition(
                        name="Re-Review Gate",
                        evaluator=review_is_approved,
                        steps=[persist_step],
                        else_steps=[
                            Step(
                                name="Fail Workflow",
                                executor=timed_step("Fail Workflow", fail_workflow_fn),
                                max_retries=0,
                            )
                        ],
                    ),
                ],
            ),
        ],
        debug_mode=settings.agno_debug,
        telemetry=False,
    )

