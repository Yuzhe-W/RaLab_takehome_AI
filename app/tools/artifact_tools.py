from __future__ import annotations

import json
from pathlib import Path

from app.models.outputs import WorkflowOutput
from app.tools.crm_tools import ensure_parent_dir


def write_json_artifact(path: str | Path, output: WorkflowOutput) -> Path:
    resolved = ensure_parent_dir(path)
    resolved.write_text(output.model_dump_json(indent=2), encoding="utf-8")
    return resolved


def render_markdown(output: WorkflowOutput) -> str:
    lines: list[str] = [
        "# RevOps Prioritization Report",
        "",
        f"**Run ID:** {output.run_id}",
        "",
        "## Summary",
        "",
        output.summary,
        "",
        "## Lead Decisions",
        "",
    ]
    for decision in output.decisions:
        lines.extend(
            [
                f"### {decision.priority_rank}. {decision.lead_id} - {decision.status}",
                "",
                f"- ICP fit: {decision.fit.ideal_customer_profile_fit}",
                f"- Urgency: {decision.fit.urgency_score}",
                f"- Risk: {decision.fit.risk_score}",
                f"- Confidence: {decision.fit.confidence:.2f}",
                f"- Summary: {decision.enrichment.summary}",
                "- Actions:",
            ]
        )
        for action in decision.actions:
            lines.append(
                f"  - [{action.priority}] {action.action} ({action.owner}, {action.due_in_days}d): {action.rationale}"
            )
        lines.append("")

    lines.extend(["## Global Recommendations", ""])
    for recommendation in output.global_recommendations:
        lines.append(f"- {recommendation}")

    lines.extend(["", "## Review", "", f"- Approved: {output.review.approved}"])
    for issue in output.review.issues:
        lines.append(f"- Issue: {issue}")

    return "\n".join(lines).strip() + "\n"


def write_markdown_artifact(path: str | Path, output: WorkflowOutput) -> Path:
    resolved = ensure_parent_dir(path)
    resolved.write_text(render_markdown(output), encoding="utf-8")
    return resolved


def append_jsonl(path: str | Path, record: dict) -> Path:
    resolved = ensure_parent_dir(path)
    with resolved.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
    return resolved
