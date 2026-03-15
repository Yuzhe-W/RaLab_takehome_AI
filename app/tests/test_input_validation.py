from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from app.models.inputs import WorkflowInput
from app.tools.crm_tools import load_json_payload


def test_malformed_input_fails_validation() -> None:
    payload = load_json_payload(Path("examples/malformed_leads.json"))

    with pytest.raises(ValidationError):
        WorkflowInput.model_validate(payload)

