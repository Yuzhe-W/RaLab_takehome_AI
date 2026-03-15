from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pydantic import ValidationError

from app.config import get_settings
from app.models.outputs import PersistedRunResult
from app.tools.artifact_tools import append_jsonl
from app.tools.crm_tools import ensure_dirs, load_json_payload
from app.tools.observability import build_run_log, start_run_clock
from app.workflows.revops_workflow import build_workflow


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the RevOps Agno workflow.")
    parser.add_argument("--input", required=True, help="Path to the input JSON payload.")
    parser.add_argument(
        "--simulate-review-reject-once",
        action="store_true",
        help="Force the first review to fail so the repair path can be demonstrated.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    settings = get_settings()
    ensure_dirs(settings.demo_dir, settings.tmp_dir)
    workflow = build_workflow(settings)
    payload = load_json_payload(Path(args.input))
    additional_data: dict = {}
    start_run_clock(additional_data)

    if args.simulate_review_reject_once:
        additional_data["simulate_reviewer_reject_once"] = True

    try:
        run_output = workflow.run(input=payload, additional_data=additional_data)
        persisted = PersistedRunResult.model_validate(run_output.content)
        append_jsonl(
            settings.log_path,
            build_run_log(
                run_output,
                additional_data,
                status="success",
                content_summary=persisted.output.summary,
            ),
        )
        print(f"Run complete. JSON: {persisted.json_path}")
        print(f"Markdown: {persisted.markdown_path}")
        print(persisted.output.summary)
        return 0
    except ValidationError as exc:
        append_jsonl(settings.log_path, build_run_log(None, additional_data, status="validation_error", error=str(exc)))
        print(exc, file=sys.stderr)
        return 1
    except Exception as exc:  # pragma: no cover
        append_jsonl(settings.log_path, build_run_log(None, additional_data, status="failed", error=str(exc)))
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
