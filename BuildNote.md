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

