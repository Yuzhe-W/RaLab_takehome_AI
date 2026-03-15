# RevOps Agno Demo

## Overview

This project implements **Option D: Operators Team**, focused on a **Revenue Operations / Sales Ops** workflow.

It takes a batch of inbound leads, normalizes the records, runs parallel specialist analysis, generates recommended follow-up actions, reviews the result, and writes both JSON and Markdown output artifacts.

The workflow is built with **Agno `Workflow`** primitives and uses typed Pydantic handoffs throughout.

## Why This Track

Revenue Operations is a strong fit for the take-home because it:

- demonstrates a practical business workflow
- supports typed structured input and output
- avoids brittle browser dependencies
- works well with a reproducible local demo dataset
- makes multi-agent decomposition easy to show

## Agent Architecture

The system uses a real multi-agent pattern:

`Workflow coordinator -> Intake -> Parallel specialists -> Action planner -> Reviewer -> Repair loop if needed`

Concrete components:

- `Workflow coordinator`: Agno workflow orchestrates all steps, branching, and persistence
- `Intake Agent`: validates and normalizes lead records
- `Classification Agent`: scores ICP fit, urgency, and risk
- `Enrichment Agent`: extracts buying signals, risk signals, and missing context
- `Action Agent`: turns structured analysis into prioritized next actions
- `Reviewer Agent`: checks coherence, completeness, and whether repair is needed

This satisfies the assignment requirement for:

- 1 coordinating layer
- 2 specialist agents
- 1 output/review step

## Workflow Steps

The workflow is defined in [app/workflows/revops_workflow.py](/d:/RALab_AI_Demo/app/workflows/revops_workflow.py) and the step logic lives in [app/workflows/step_functions.py](/d:/RALab_AI_Demo/app/workflows/step_functions.py).

Execution order:

1. Input validation via `WorkflowInput`
2. `Intake Agent`
3. `Parallel Analysis`
4. `Merge Analysis`
5. `Action Agent`
6. `Assemble Output`
7. `Review Agent`
8. `Repair Draft` and `Re-Review` if the reviewer rejects the draft
9. `Persist Artifacts`

## Typed Models and Interfaces

The typed schemas are defined in:

- [app/models/inputs.py](/d:/RALab_AI_Demo/app/models/inputs.py)
- [app/models/domain.py](/d:/RALab_AI_Demo/app/models/domain.py)
- [app/models/outputs.py](/d:/RALab_AI_Demo/app/models/outputs.py)
- [app/models/state.py](/d:/RALab_AI_Demo/app/models/state.py)

Key typed objects include:

- `WorkflowInput`
- `NormalizedLead`
- `FitAssessment`
- `EnrichmentResult`
- `MergedLeadAnalysis`
- `ActionItem`
- `LeadDecision`
- `ReviewResult`
- `WorkflowOutput`

## Tools Used

The workflow uses a small local toolset:

- [app/tools/crm_tools.py](/d:/RALab_AI_Demo/app/tools/crm_tools.py): input loading, prompt loading, directory helpers
- [app/tools/scoring_tools.py](/d:/RALab_AI_Demo/app/tools/scoring_tools.py): deterministic scoring, ranking, signal extraction
- [app/tools/artifact_tools.py](/d:/RALab_AI_Demo/app/tools/artifact_tools.py): JSON and Markdown artifact writing
- [app/tools/observability.py](/d:/RALab_AI_Demo/app/tools/observability.py): per-step timing, workflow timing, run-log formatting

## Runtime Modes

The project supports two execution modes:

- Default mode: deterministic local specialist executors for reliable offline demo runs
- Optional model-backed mode: Agno `Agent` wrappers using OpenAI, enabled with `USE_MODEL_AGENTS=true`

This choice keeps the submission runnable even without external credentials while still using Agno agents and workflows in the intended structure.

## Setup

### Requirements

- Python 3.10+

### Install

```bash
pip install -e .[dev]
```

If editable install is not needed, this also works:

```bash
pip install agno pydantic pydantic-settings pytest
```

### Optional environment variables

Copy [.env.example](/d:/RALab_AI_Demo/.env.example) to `.env` and set values as needed.

- `USE_MODEL_AGENTS=false`
- `OPENAI_API_KEY=...`
- `OPENAI_MODEL=gpt-4o-mini`
- `AGNO_DEBUG=false`

## Run

Happy-path demo:

```bash
python -m app.main --input examples/demo_leads.json
```

Repair-loop demo:

```bash
python -m app.main --input examples/demo_leads.json --simulate-review-reject-once
```

Run tests:

```bash
python -m pytest
```

## Demo UX

This submission uses the acceptable fallback demo UX from the exercise:

- CLI execution
- readable Markdown artifact
- structured JSON artifact
- structured JSONL run logs

The explicit terminal-demo guide is in [demo/terminal_demo.md](/d:/RALab_AI_Demo/demo/terminal_demo.md).

AgentOS entrypoint is also wired in [app/agent_os.py](/d:/RALab_AI_Demo/app/agent_os.py), but the primary demo path here is terminal-first and reproducible.

## Example Input and Output

Representative inputs:

- [examples/demo_leads.json](/d:/RALab_AI_Demo/examples/demo_leads.json)
- [examples/malformed_leads.json](/d:/RALab_AI_Demo/examples/malformed_leads.json)

Representative output artifacts:

- [demo/latest_run.json](/d:/RALab_AI_Demo/demo/latest_run.json)
- [demo/latest_run.md](/d:/RALab_AI_Demo/demo/latest_run.md)
- [demo/run_logs.jsonl](/d:/RALab_AI_Demo/demo/run_logs.jsonl)

## Observability

The workflow tracks:

- total workflow latency
- per-step latency
- success or failure status
- retry count
- token usage if available from model-backed runs

This data is written to [demo/run_logs.jsonl](/d:/RALab_AI_Demo/demo/run_logs.jsonl).

## Resilience

The implementation includes at least two explicit failure-handling scenarios:

- malformed input
  - enforced through `WorkflowInput` Pydantic validation
  - covered by [app/tests/test_input_validation.py](/d:/RALab_AI_Demo/app/tests/test_input_validation.py)
- invalid output requiring repair
  - reviewer can reject the draft
  - workflow runs one repair loop and re-reviews
  - covered by [app/tests/test_review_retry.py](/d:/RALab_AI_Demo/app/tests/test_review_retry.py)
- partial source data
  - leads with missing fields are preserved and explicitly marked with missing-context flags

## Tests

Focused tests are included in:

- [app/tests/test_input_validation.py](/d:/RALab_AI_Demo/app/tests/test_input_validation.py)
- [app/tests/test_review_retry.py](/d:/RALab_AI_Demo/app/tests/test_review_retry.py)
- [app/tests/test_end_to_end_demo.py](/d:/RALab_AI_Demo/app/tests/test_end_to_end_demo.py)


## AI-Assisted Build Notes

I used Codex as the primary AI coding assistant for this take-home.

AI sped up these parts of the build:
- turning the take-home prompt into a scoped implementation plan and practical project layout
- drafting the first pass of the Pydantic schemas and agent prompt files
- generating repetitive boilerplate for artifact writing, observability helpers, and focused tests

AI was useful, but it was not reliable enough to use without verification:
- the first-pass Agno workflow code needed correction after I checked the actual package APIs locally
- I had to verify how Agno `Parallel` step outputs are exposed to downstream steps before the merge logic worked correctly
- I had to tighten the repair-loop flow so rejected drafts were re-reviewed and either persisted or failed cleanly
- I changed the action-planning path to respect `max_actions_per_lead` after the initial implementation ignored that constraint

What I personally implemented, debugged, and changed:
- defined the initial Agno workflow structure and step responsibilities for the RevOps use case
- verified Agno constructor signatures and workflow behavior against the installed package
- corrected step wiring and downstream access to parallel branch outputs
- added a deterministic fallback execution path so the project runs locally without model credentials
- implemented structured JSONL observability with workflow latency, per-step latency, status, and retry count
- added and ran focused tests for malformed input, repair-loop behavior, and the end-to-end demo path

My approach was to use AI for speed on the first pass, then manually validate assumptions, fix API mismatches, and make the workflow reliable enough to run repeatedly.



## Tradeoffs and Known Limitations

- The default run path uses deterministic specialist logic so the demo is reliable without API credentials.
- Model-backed Agno agents are optional rather than mandatory in the default path.
- The demo uses local static lead data rather than a live CRM integration.
- The review loop is intentionally limited to one repair iteration to keep behavior bounded.
- The demo is terminal-based rather than a polished UI.
- AgentOS wiring exists, but this submission does not include a recorded UI walkthrough.
- Token usage is only populated when the run uses model-backed agent execution.


## Repository Structure

```text
app/
  agents/
  models/
  prompts/
  tests/
  tools/
  workflows/
examples/
demo/
```

## Current Deliverable Status

- Repository contents and run instructions: present locally
- README with required explanation: present in this file
- Demo: present as terminal demo plus logs
- Example output artifact: present in `demo/`
- Brief build notes: present in this file

The only deliverable that is not something I can create from inside this workspace is the actual hosted GitHub remote. The repository contents are prepared for that step.
