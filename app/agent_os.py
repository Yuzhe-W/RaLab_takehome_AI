from __future__ import annotations

from app.config import get_settings
from app.workflows.revops_workflow import build_workflow


settings = get_settings()
workflow = build_workflow(settings)

