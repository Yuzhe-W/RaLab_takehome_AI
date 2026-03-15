# RevOps Agno Build Blueprint

## Goal

Build a small, reliable multi-agent Revenue Operations workflow using Agno. The workflow should take a batch of inbound leads or opportunities, normalize the records, score them, extract useful signals, recommend next actions, review the output, and write both machine-readable and human-readable artifacts.

This blueprint is intentionally scoped to optimize for:

- end-to-end reliability
- clear multi-agent orchestration
- typed handoffs
- observability
- demo readiness

## Recommended Track

Choose **Option D: Operators Team**, specifically a **Revenue Operations** workflow.

This is the strongest implementation path because it:

- avoids brittle browser automation
- does not depend on live market data
- supports a realistic business use case
- works well with local demo datasets
- makes typed schemas and structured outputs straightforward

## Agno Architecture Choice

Use an Agno `Workflow` as the coordinator.

Recommended orchestration pattern:

`Input -> Intake -> Parallel Analysis -> Action Planning -> Review -> Persist`

This gives you:

- 1 coordinating workflow
- 2 parallel specialists
- 1 downstream action specialist
- 1 explicit review step

## Folder Layout

```text
repo/
  README.md
  pyproject.toml
  .env.example
  app/
    config.py
    main.py
    agent_os.py
    agents/
      intake.py
      classifier.py
      enricher.py
      action.py
      reviewer.py
    workflows/
      revops_workflow.py
      step_functions.py
    models/
      inputs.py
      domain.py
      outputs.py
      state.py
    tools/
      crm_tools.py
      scoring_tools.py
      artifact_tools.py
      observability.py
    prompts/
      intake.md
      classifier.md
      enricher.md
      action.md
      reviewer.md
    tests/
      test_input_validation.py
      test_review_retry.py
      test_end_to_end_demo.py
  examples/
    demo_leads.json
    malformed_leads.json
    expected_output.md
  demo/
    latest_run.json
    latest_run.md
    run_logs.jsonl
  tmp/
```

## Data Model Plan

Use Pydantic models for all workflow inputs, handoffs, and outputs.

### `app/models/inputs.py`

#### `LeadRecord`

- `lead_id: str`
- `company_name: str`
- `contact_name: str | None`
- `email: str | None`
- `title: str | None`
- `source: Literal["web_form", "event", "inbound_email", "referral", "other"]`
- `employee_count: int | None`
- `industry: str | None`
- `annual_revenue_band: str | None`
- `country: str | None`
- `notes: list[str]`
- `last_activity_at: datetime | None`
- `opportunity_stage: str | None`
- `amount: float | None`

#### `WorkflowInput`

- `run_id: str`
- `batch_name: str`
- `leads: list[LeadRecord]`
- `operator_goal: str = "prioritize follow-up"`
- `max_actions_per_lead: int = 3`

### `app/models/domain.py`

#### `NormalizedLead`

- normalized version of `LeadRecord`
- `data_quality_flags: list[str]`
- `missing_fields: list[str]`

#### `FitAssessment`

- `ideal_customer_profile_fit: int` with range `0-100`
- `urgency_score: int` with range `0-100`
- `risk_score: int` with range `0-100`
- `confidence: float` with range `0-1`
- `reasons: list[str]`

#### `EnrichmentResult`

- `lead_id: str`
- `summary: str`
- `buying_signals: list[str]`
- `risk_signals: list[str]`
- `missing_context: list[str]`
- `recommended_research: list[str]`

#### `ActionItem`

- `lead_id: str`
- `priority: Literal["P1", "P2", "P3"]`
- `owner: str`
- `action: str`
- `rationale: str`
- `due_in_days: int`
- `confidence: float`

#### `LeadDecision`

- `lead_id: str`
- `status: Literal["pursue_now", "nurture", "hold", "needs_data"]`
- `priority_rank: int`
- `fit: FitAssessment`
- `enrichment: EnrichmentResult`
- `actions: list[ActionItem]`

### `app/models/outputs.py`

#### `ReviewResult`

- `approved: bool`
- `issues: list[str]`
- `repair_instructions: list[str]`

#### `WorkflowOutput`

- `run_id: str`
- `summary: str`
- `decisions: list[LeadDecision]`
- `global_recommendations: list[str]`
- `review: ReviewResult`

### `app/models/state.py`

#### `WorkflowState`

- `input: WorkflowInput`
- `normalized_leads: list[NormalizedLead] = []`
- `classifications: list[FitAssessment] = []`
- `enrichments: list[EnrichmentResult] = []`
- `actions: list[ActionItem] = []`
- `draft_output: WorkflowOutput | None = None`
- `review: ReviewResult | None = None`
- `retry_count: int = 0`

## Agent Design

### Intake Agent

**Purpose**

- validate and normalize CRM-style input
- identify missing business context
- surface data quality problems

**Prompt**

```text
You are the Intake Agent for a revenue operations workflow.
Your job is to convert raw lead records into normalized structured records.
Do not rank or recommend actions.
Identify missing required business context and data quality issues.
Return only the requested structured schema.
If data is missing, preserve the record and mark the missing fields explicitly.
```

### Classification Agent

**Purpose**

- score ICP fit
- score urgency
- score risk
- explain each score with evidence

**Prompt**

```text
You are the Classification Agent.
Evaluate each normalized lead for ICP fit, urgency, and pipeline risk.
Base scores only on the provided fields and notes.
Do not invent firmographic facts.
Each score must include short evidence-based reasons.
When evidence is weak, reduce confidence and say why.
Return only the requested structured schema.
```

### Enrichment Agent

**Purpose**

- summarize account notes
- extract buying signals
- extract risk signals
- identify unknowns and missing context

**Prompt**

```text
You are the Enrichment Agent.
Read normalized lead data and account notes.
Extract buying signals, risk signals, unknowns, and concise summaries.
Do not assign final priority or next steps.
If notes are sparse, say exactly what information is missing.
Return only the requested structured schema.
```

### Action Agent

**Purpose**

- generate operator-ready next steps
- translate analysis into concrete work
- keep actions short, specific, and evidence-backed

**Prompt**

```text
You are the Action Agent.
Create concrete next actions for a revenue operator or AE.
Actions must be specific, short, and tied to evidence from scoring and enrichment.
Prefer operational recommendations such as outreach, qualification, research, routing, or nurture.
Limit to the configured maximum actions per lead.
Return only the requested structured schema.
```

### Reviewer Agent

**Purpose**

- check completeness
- detect contradictions
- reject unsupported claims
- gate final output quality

**Prompt**

```text
You are the Review Agent.
Check the final output for schema completeness, contradictions, unsupported claims, and low-utility actions.
Approve only if every lead has a coherent status, rank, rationale, and action list.
If not approved, produce precise repair instructions.
Do not rewrite the output yourself unless explicitly asked.
Return only the requested structured schema.
```

## Workflow Definition

Implement the Revenue Operations system as a single Agno workflow with named steps.

### Step 1: `validate_input_step`

**Type**

- workflow boundary validation using `input_schema=WorkflowInput`

**Purpose**

- reject malformed input before any agent runs

### Step 2: `intake_step`

**Type**

- Agno step using the `Intake Agent`

**Input**

- `WorkflowInput`

**Output**

- `list[NormalizedLead]`

### Step 3: `parallel_analysis`

**Type**

- parallel block

**Children**

- `classification_step`
- `enrichment_step`

**Purpose**

- run two independent specialists concurrently
- strengthen the multi-agent design story
- reduce total latency

### Step 4: `merge_analysis_step`

**Type**

- Python step function

**Purpose**

- join classification and enrichment outputs by `lead_id`
- fail cleanly if a join is incomplete
- create intermediate decision shells for each lead

### Step 5: `action_step`

**Type**

- Agno step using the `Action Agent`

**Input**

- merged structured lead analysis

**Output**

- `list[ActionItem]`

### Step 6: `assemble_output_step`

**Type**

- Python step function

**Purpose**

- build final `WorkflowOutput`
- rank leads
- generate top-line operator summary

### Step 7: `review_step`

**Type**

- Agno step using the `Reviewer Agent`

**Input**

- draft `WorkflowOutput`

**Output**

- `ReviewResult`

### Step 8: `approval_condition`

**Type**

- conditional branch

**Logic**

- if approved, continue to persistence
- if rejected, route to repair

### Step 9: `repair_step`

**Type**

- Python repair function or a targeted agent re-run

**Purpose**

- apply reviewer instructions once
- keep retry behavior explicit and bounded

**Rule**

- allow exactly one repair loop

### Step 10: `persist_artifacts_step`

**Type**

- Python step function

**Purpose**

- write output artifacts
- append execution logs

**Artifacts**

- `demo/latest_run.json`
- `demo/latest_run.md`
- `demo/run_logs.jsonl`

## Step Function Responsibilities

### `merge_results_fn(step_input)`

Responsibilities:

- read outputs from `Classification` and `Enrichment`
- ensure matching `lead_id` coverage
- reject partial merges
- return merged structured payload

### `assemble_output_fn(step_input)`

Responsibilities:

- combine fit, enrichment, and actions
- sort leads by actionability and urgency
- assign `priority_rank`
- generate concise operator summary

Suggested ranking order:

- `pursue_now`
- `nurture`
- `hold`
- `needs_data`

Then sort within the status bucket by urgency and fit.

### `write_artifacts_fn(step_input)`

Responsibilities:

- write final JSON output
- write markdown summary
- append structured log entries with latency and status

## Failure Handling Plan

Implement at least these two explicit failure scenarios.

### 1. Input Validation Failure

Scenario:

- malformed lead batch
- missing required fields
- invalid value types

Handling:

- fail fast through Pydantic validation
- print readable CLI error
- record failed status in run logs

### 2. Review Failure

Scenario:

- contradictory classification
- unsupported action recommendation
- missing rationale
- incomplete schema output

Handling:

- reviewer returns `approved = false`
- workflow routes to repair
- repair executes once
- if still invalid, fail with issues attached

Optional third resilience case:

- partial source data
- continue with degraded confidence and explicit missing-context flags

## Tools Plan

Keep tools minimal and local.

### `crm_tools.py`

- load demo lead batch
- optionally fetch local account history or prior notes

### `scoring_tools.py`

- reusable deterministic helper functions for ranking or confidence defaults

### `artifact_tools.py`

- write JSON and markdown outputs

### `observability.py`

- collect workflow latency
- collect per-step latency
- collect success or failure
- collect token usage if available
- format logs for `run_logs.jsonl`

## Observability Plan

Track at minimum:

- total workflow latency
- per-agent latency
- success or failure status
- token usage if exposed by the model or Agno runtime
- retry count

Preferred presentation:

- AgentOS UI for traces and step visibility

Fallback:

- CLI plus structured JSON logs

## Runtime Entry Points

### `app/main.py`

Purpose:

- CLI entrypoint for local execution

Suggested command:

```bash
python -m app.main --input examples/demo_leads.json
```

### `app/agent_os.py`

Purpose:

- register the workflow for AgentOS UI or Control Plane demo

## Demo Dataset Plan

Create two input files.

### `examples/demo_leads.json`

Use 5 to 10 realistic records with variation such as:

- strong inbound fit with clear urgency
- medium fit but weak data quality
- low fit with high activity
- account with missing notes
- account with risk signals

### `examples/malformed_leads.json`

Use for validation and resilience testing.

Examples:

- missing `lead_id`
- invalid `source`
- wrong type for `employee_count`

## Test Plan

Keep tests focused and high-signal.

### `test_input_validation.py`

Verify:

- malformed inputs fail with readable errors

### `test_review_retry.py`

Verify:

- a rejected draft triggers exactly one repair path

### `test_end_to_end_demo.py`

Verify:

- demo dataset runs end-to-end
- expected output files are created

## Output Artifact Shape

Generate two outputs for every run.

### JSON Output

Use for:

- structured inspection
- debugging
- grading against typed expectations

### Markdown Output

Use for:

- readable demo artifact
- operator-facing summary

Suggested markdown structure:

- run summary
- prioritized lead list
- rationale per lead
- recommended next actions
- global recommendations

## README Plan

Make sure the final README clearly explains:

- chosen track
- why RevOps was selected
- agent architecture
- workflow step sequence
- schemas and typed handoffs
- tools used
- observability approach
- failure handling
- demo instructions
- AI-assisted coding notes
- tradeoffs and known limitations

## Scope Guardrails

Do not overbuild.

Keep the submission to:

- 1 workflow
- 4 agents
- 2 to 4 simple tools
- 1 parallel branch
- 1 review gate
- 1 repair loop
- 1 demo dataset
- 2 or 3 focused tests

This is the right level for the assignment rubric.

## Suggested Build Order

1. Create Pydantic schemas.
2. Create demo input files.
3. Implement agent prompt files.
4. Implement agent definitions.
5. Implement workflow skeleton and named steps.
6. Add merge, assemble, and persist step functions.
7. Add observability logging.
8. Run the happy-path demo.
9. Add the repair loop.
10. Add focused tests.
11. Finish README and demo artifacts.

## Deliverable Positioning

If implemented as described, this project should present as:

- a real multi-agent system rather than a single prompt split into roles
- a cleanly typed and maintainable workflow
- a practical business-useful demo
- a reliable submission with visible traces and resilience

## Reference Links

- Workflows overview: <https://docs.agno.com/workflows/overview>
- Building workflows: <https://docs.agno.com/workflows/building-workflows>
- Workflow with input schema: <https://docs.agno.com/workflows/usage/workflow-with-input-schema>
- Workflow metrics: <https://docs.agno.com/sessions/metrics/workflow>
- Tracing setup: <https://docs.agno.com/tracing/basic-setup>
- AgentOS workflow UI: <https://docs.agno.com/agent-os/studio/workflows>
