from __future__ import annotations

from pathlib import Path

from app.config import get_settings
from app.models.outputs import PersistedRunResult
from app.tools.crm_tools import load_json_payload
from app.tools.observability import start_run_clock
from app.workflows.revops_workflow import build_workflow


def test_demo_workflow_creates_artifacts() -> None:
    settings = get_settings()
    workflow = build_workflow(settings)
    payload = load_json_payload(Path("examples/demo_leads.json"))
    additional_data: dict = {}
    start_run_clock(additional_data)

    run_output = workflow.run(input=payload, additional_data=additional_data)
    result = PersistedRunResult.model_validate(run_output.content)

    assert result.output.review.approved is True
    assert Path(result.json_path).exists()
    assert Path(result.markdown_path).exists()

