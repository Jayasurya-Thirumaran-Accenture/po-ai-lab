# Production AI lifecycle checklist (copy to out/lifecycle-checklist.md)
For each component, record what this lab already does and what you would add before production (Section 1.1).

| # | Component | What this lab already does | What I would add for production | Priority (H/M/L) |
|---|---|---|---|---|
| 1 | Input guardrails (prompt injection, PII masking) | PIIMiddleware; `<document>` delimiters; "data, not instructions" standard; browser allow-list | | |
| 2 | Caching (exact, semantic, session memory) | Thread memory via checkpointer; outputs reused between stages; optional exact cache (LAB_CACHE) | | |
| 3 | RAG pipeline (chunking, embeddings, vector DB, refresh) | Keyword search over document sections (offline); Atlassian search (online); claim-level citations | | |
| 4 | Model gateway (timeouts, retries, fallback, cost tracking, business rules) | Single factory; temperature 0; call budgets; approval gate; optional timeout, retries, fallback | | |
| 5 | Output validation (schemas, output guardrails) | Pydantic schemas; validate_stories.py; verifier agent; trace confidence validator | | |
| 6 | Observability dashboards (cost, tokens, latency, per-prompt) | out/run-log.csv; optional LangSmith tracing; plans, approvals and used.log | | |
| 7 | Evals (test before shipping) | tests/ regression checks against planted answers; KPIs | | |

The one component I would add first, and why:
