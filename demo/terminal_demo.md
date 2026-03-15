# Terminal Demo

## Happy Path

Run:

```bash
python -m app.main --input examples/demo_leads.json
```

Expected behavior:

- validates the input payload
- runs intake, classification, enrichment, action planning, review, and persistence
- writes JSON and Markdown output artifacts
- appends a structured run log entry

Primary artifacts:

- [latest_run.json](/d:/RALab_AI_Demo/demo/latest_run.json)
- [latest_run.md](/d:/RALab_AI_Demo/demo/latest_run.md)
- [run_logs.jsonl](/d:/RALab_AI_Demo/demo/run_logs.jsonl)

## Repair Loop Demo

Run:

```bash
python -m app.main --input examples/demo_leads.json --simulate-review-reject-once
```

Expected behavior:

- forces the first review to reject the draft
- executes the single repair step
- runs a second review
- persists the repaired output if the re-review passes

Evidence of repair execution:

- `retry_count` increments in [run_logs.jsonl](/d:/RALab_AI_Demo/demo/run_logs.jsonl)
- the per-step metrics include `Repair Draft` and `Re-Review`

## Validation Failure Demo

Run:

```bash
python -m app.main --input examples/malformed_leads.json
```

Expected behavior:

- schema validation fails
- the process exits non-zero
- a failed run entry is appended to [run_logs.jsonl](/d:/RALab_AI_Demo/demo/run_logs.jsonl)

