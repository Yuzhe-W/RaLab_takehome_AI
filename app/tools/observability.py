from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from agno.run.workflow import WorkflowRunOutput
from agno.workflow import StepInput, StepOutput


def start_run_clock(additional_data: dict[str, Any]) -> None:
    additional_data.setdefault("step_metrics", {})
    additional_data["_workflow_started_at"] = time.perf_counter()
    additional_data.setdefault("retry_count", 0)


def timed_step(step_name: str, fn: Callable[[StepInput], StepOutput]) -> Callable[[StepInput], StepOutput]:
    def wrapped(step_input: StepInput) -> StepOutput:
        step_metrics = step_input.additional_data.setdefault("step_metrics", {})
        started_at = time.perf_counter()
        try:
            output = fn(step_input)
            step_metrics[step_name] = {
                "latency_ms": round((time.perf_counter() - started_at) * 1000, 2),
                "success": output.success,
                "error": output.error,
            }
            return output
        except Exception as exc:
            step_metrics[step_name] = {
                "latency_ms": round((time.perf_counter() - started_at) * 1000, 2),
                "success": False,
                "error": str(exc),
            }
            raise

    return wrapped


def build_run_log(
    run_output: WorkflowRunOutput | None,
    additional_data: dict[str, Any],
    *,
    status: str,
    error: str | None = None,
    content_summary: str | None = None,
) -> dict[str, Any]:
    total_latency_ms = None
    started_at = additional_data.get("_workflow_started_at")
    if started_at is not None:
        total_latency_ms = round((time.perf_counter() - started_at) * 1000, 2)

    token_usage: dict[str, Any] = {}
    if run_output and run_output.step_executor_runs:
        prompt_tokens = 0
        completion_tokens = 0
        total_tokens = 0
        for executor_run in run_output.step_executor_runs:
            metrics = getattr(executor_run, "metrics", None)
            if not metrics:
                continue
            prompt_tokens += getattr(metrics, "input_tokens", 0) or 0
            completion_tokens += getattr(metrics, "output_tokens", 0) or 0
            total_tokens += getattr(metrics, "total_tokens", 0) or 0
        token_usage = {
            "input_tokens": prompt_tokens,
            "output_tokens": completion_tokens,
            "total_tokens": total_tokens,
        }

    return {
        "run_id": getattr(run_output, "run_id", None),
        "workflow_name": getattr(run_output, "workflow_name", "revops-prioritization-workflow"),
        "status": status,
        "error": error,
        "summary": content_summary,
        "total_latency_ms": total_latency_ms,
        "per_step": additional_data.get("step_metrics", {}),
        "retry_count": additional_data.get("retry_count", 0),
        "token_usage": token_usage,
    }
