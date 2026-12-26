# po-ai-lab · AI-Assisted Delivery Lifecycle with LangChain Agents
Role-based lab for **Product Owners, Scrum Masters and Analysts**. Companion repository to the
PO/SM/Analyst LangChain implementation guide, which is distributed separately. All data is synthetic.

Four LangChain agents, one per stage, run from the terminal:

| Stage | Command | Output |
|---|---|---|
| 1 · Discover | `python -m lab.cli discover "late checkout"` then `python -m lab.cli verify S1-discovery.json` | `out/S1-discovery.md/.json`, `out/S1-verify.md` |
| 2 · Specify | `python -m lab.cli stories FRD-LCO-001` → `python tools/validate_stories.py out/S2-stories.json` → `python tools/approve.py out/S2-stories.json` → `python -m lab.cli publish S2-stories.json` | stories in the offline Jira mock, `out/keymap.json` |
| 3 · Verify UI | `python -m lab.cli ux-audit "Frames Request, Confirmation, Declined; states default, loading, error"` → `python -m lab.cli remediate "Confirmed: G1, G2, G3, G4, G5, G7. Intended change: G6"` | `out/S3-gap-report.md`, `out/S3-remediation.json` |
| 4 · Trace | `python -m lab.cli trace "Missing Requirement"` → approve and publish `S4-links.json` → `python tools/trace_report.py` | `out/S4-trace.md`, `out/S4-trace-matrix.html` |

**Cursor is the editor and terminal only. Do not use Cursor's Agent, Agent mode or Plan mode.**
Every AI action in this lab comes from the LangChain agents you run.

## Setup (pre-lab, ~45 min)
```bash
python -m venv .venv
. .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip freeze > requirements.lock  # record the exact versions that worked
cp .env.example .env            # add your model API key; keep LAB_MODE=offline
python -m pytest tests/test_offline_safety.py   # model-free checks of the safety stack and data
python -m lab.cli discover "list the legacy documents only"   # smoke test: expect 8 documents
```
Demo app (Stage 3 online mode): `cd lab-data/app && npm install && npm run dev` → http://localhost:5173/late-checkout
(no dependencies; Node 20+). Use the yellow demo bar to switch tier and scenario.

Gate test (Section 2.7 step 4): `cp lab-data/samples/S2-stories.sample.json out/S2-stories.json`, then
`python -m lab.cli publish S2-stories.json` **before** approving anything. Every write must come back `BLOCKED`.

## Repository layout
```
AGENTS.md                 standards loaded into every agent's system prompt
lab/                      settings · schemas · tools_local · tools_online · guards · factory · render · cli · supervisor
lab/prompts/              discover · verify · stories · ux_audit · remediate · trace · publish
tools/                    validate_stories · approve · trace_report · reset_lab
tests/                    offline safety tests · Stage 1 and Stages 2-4 regression evals
lab-data/legacy/          8 legacy documents (Stage 1)
lab-data/requirements/    FRD-LCO-001 (FR-1…FR-9)
lab-data/reference-stories.csv   12 delivered stories (estimation anchors)
lab-data/figma/           LCO-frames.json + png/ (approved design, offline)
lab-data/app/             demo app with planted UI gaps
lab-data/app-capture/     captures.json + shots/ (offline capture of the build)
lab-data/jira-mock/       issues.json (offline Jira) + issues.initial.json (reset copy)
lab-data/defects/         defects.csv (15 defects; 6 "Missing Requirement")
lab-data/capstone/        Mobile Key Sharing dataset (Section 8.1, LAB_DATASET=capstone)
lab-data/samples/         one-story sample for the gate test
docs/templates/           metrics.md and lifecycle-checklist.md (copy to out/)
out/                      everything the agents produce
```

## Production AI lifecycle (guide Section 1.1)
| Component | In this repository |
|---|---|
| 1 Input guardrails | `PIIMiddleware` (factory), `<document>` wrapping (tools_local), standards (AGENTS.md), browser allow-list (guards) |
| 2 Caching | checkpointer thread memory; optional exact cache `LAB_CACHE=true` |
| 3 RAG pipeline | keyword retrieval with claim-level citations (offline); Atlassian search (online) |
| 4 Model gateway | `lab/factory.py` single front door: temperature 0, call budgets, timeout/retries, optional `LAB_FALLBACK_MODEL`, approval gate |
| 5 Output validation | Pydantic schemas, `TraceRow` confidence validator, `tools/validate_stories.py`, verifier agent |
| 6 Observability | `out/run-log.csv` (tokens, seconds, prompt version per run); optional LangSmith tracing |
| 7 Evals | `tests/` regression checks against the planted answers |

## Differences from the code printed in the guide
These small changes make the repository runnable and safer; the guide's commands are unchanged.
- `guards.py`: generic "execute"-style tool names are treated as write-capable (no read access in analysis stages, always gated and paused for human approval).
- `approve.py`: each approval gets a unique run id, so a failed call can be re-approved without editing `used.log`.
- `schemas.TraceRow`: rejects an origin when confidence is below 50 (rule enforced in code).
- `tools_local.py`: search snippets are wrapped in `<document>` tags; `LAB_DATASET=capstone` switches the data folders.
- `tools_online.py`: the Figma call is asynchronous (non-blocking).
- `factory.py` / `cli.py`: optional Section 8.5 hardening (cache, timeout, retries, fallback) and a per-run log.
- `trace_report.py` accepts an input path (core or capstone).
- `factory.py`: structured output is produced with `ToolStrategy` (a tool call) instead of provider "json mode". JSON mode and tool calling cannot be combined on some providers (e.g. Groq returns HTTP 400); the tool strategy works wherever tool calling does, so the schema-validated output is portable across providers.
- `settings.py` / `factory.py`: optional `LAB_MODEL_MAX_TOKENS` (0 = provider default). Raise it for reasoning models whose reasoning plus a large structured result (e.g. the Discovery object) can overrun the default and truncate the JSON tool call.
- `schemas.Story`: `dependencies` defaults to empty, so a story with no dependencies validates (and strict server-side schema checks, as on Groq, do not reject it).
- `tools_local.py`: the Jira-mock writers (`jira_create_issue`, `jira_link_issues`) hold a lock. The model can emit several write calls in one turn and LangChain may run them concurrently; without the lock the read-modify-write on `issues.json` interleaves and corrupts the file.

Verified end-to-end against live models in offline mode. All four stages run clean on `xai:grok-4.6`:
discovery (planted conflict, outdated pilot and FAQ-09 injection found; verifier ~86%), 30 stories at
9/9 FR coverage published with dependency links, a UI audit that found the 7 planted gaps with
remediation stories, and a traceability matrix. Set `LAB_MODEL_TIMEOUT` higher (e.g. 300) for reasoning models: the ~30-story
batch exceeds the 60s default. Smaller open models (e.g. Groq `gpt-oss-120b`) do the smaller stages but
are unreliable on the largest structured output, and free provider tiers rate-limit it; use a capable
tool-calling model (the guide's `xai:grok-4.6`, or an `openai:`/`anthropic:` model) for a full run.
The in-code UTF-8 stdout fix means Windows no longer needs `PYTHONUTF8=1`.

## Verify before a live session
The safety logic, validators, data and demo app were checked without a model, and agent
**construction** was verified against installed LangChain (all 7 stage agents build with the full
middleware stack; `create_agent`, the middleware classes and the langgraph checkpointer/`Command`
accept the factory's arguments on langchain 1.5.2 and later). What was **not** exercised when this
repository was generated is a real **model round-trip** — whether your model reliably follows the
schemas, calls the right tools and surfaces the planted findings. One trainer should close that with
the dry run below before any session.

### Pre-session dry run (~10 min, offline, one model key)
```bash
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt                   # installs langchain-xai; required before first run
pip freeze > requirements.lock                    # pin the versions that worked
cp .env.example .env                               # add your model key; keep LAB_MODE=offline

python -m pytest tests/test_offline_safety.py     # model-free: expect 6 passed
python -m lab.cli discover "list the legacy documents only"   # smoke test: approve plan, expect 8 docs
cp lab-data/samples/S2-stories.sample.json out/S2-stories.json
python -m lab.cli publish S2-stories.json          # GATE TEST before approving: every write must be BLOCKED

# Then run each stage once end-to-end and confirm the planted findings appear:
python -m lab.cli discover "late checkout" && python -m lab.cli verify S1-discovery.json
python -m lab.cli stories FRD-LCO-001 && python tools/validate_stories.py out/S2-stories.json
python -m lab.cli ux-audit "Frames Request, Confirmation, Declined; states default, loading, error"
python -m lab.cli trace "Missing Requirement"
python tools/reset_lab.py                           # clear out/ and restore the Jira mock before the group
```
Ready when: tests pass, the smoke test lists 8 documents, the publish gate returns `BLOCKED`, and each
stage produces its `out/` file with the planted findings (Gold conflict + FAQ-09 injection in Stage 1,
9/9 FR coverage in Stage 2, 7 gaps in Stage 3, 4 traced + 2 true gaps in Stage 4). If the human-in-the-loop
interrupt/resume shape differs in your version, adjust `review()` in `lab/cli.py`.

### Online mode setup (optional; the core lab is offline and fully verified)
`LAB_MODE` changes exactly one thing — where the tools read and write (`lab/cli.py` `tools_for`).
The agents, prompts, model gateway, approval gate, human-in-the-loop, schemas, validators and `out/`
files are identical in both modes. Online runs the **same approval gate against real services**, so
writes still happen only in the `publish` stage and still pause for human approval — but they hit a
**real Jira**. Use sandbox projects and synthetic data only; never production credentials.

| Capability | Offline (default) | Online (`LAB_MODE=online`) |
|---|---|---|
| Docs / search | `lab-data/legacy`, `lab-data/requirements` | Atlassian Rovo MCP (Confluence/Jira search) |
| Jira read/write | mock `lab-data/jira-mock/issues.json` | Atlassian Rovo MCP (real Jira project) |
| UI audit (Stage 3) | `lab-data/app-capture/captures.json` | Playwright MCP drives a browser on the running app |
| Figma design values | `lab-data/figma/LCO-frames.json` | Figma REST API (read-only) |

**1. Python dependency (easy to miss):** `pip install fastmcp` (or `fastmcp-slim[client]`).
`langchain.mcp.MCPAdapter` needs a FastMCP client that `langchain[mcp]` does not always pull in;
without it, online mode fails to import.

**2. Atlassian (Jira + Confluence)** — set in `.env`:
- a **sandbox** Atlassian Cloud site (never production), with a target Jira project and Confluence space;
- `ATLASSIAN_EMAIL` = your account email;
- `ATLASSIAN_API_TOKEN` = a token from id.atlassian.com, scoped read/write/search on `:jira` and
  `:confluence` (least privilege);
- your org must allow the Atlassian Rovo MCP app and reach `https://mcp.atlassian.com/v2/mcp`.

**3. Figma (read-only)** — set in `.env`:
- `FIGMA_TOKEN` = personal access token, read-only *file content* scope;
- `FIGMA_FILE_KEY` = the approved design file's key (from its URL). The frame node ids are in
  `lab-data/figma/LCO-frames.json` → `_meta.node_ids`.

**4. Playwright MCP (Stage 3 `ux-audit`):** Node 20+ and `npx @playwright/mcp` (first run downloads
browser binaries). **Pin the version** your trainer tested instead of `@latest`. The demo app must be
running at `LAB_APP_URL` (`cd lab-data/app && npm install && npm run dev`). `ux-audit` online uses
Figma + Playwright only; `stories`/`trace`/`verify`/`publish` use the Atlassian MCP.

**5. Model key:** same as offline (e.g. `XAI_API_KEY`); not online-specific.
**Optional LangSmith tracing:** only if your org approves it — `LANGSMITH_TRACING=true`,
`LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`.

**Verify before a live online run.** Online was not exercised end-to-end when this repository was
generated (offline is the verified path), and the MCPAdapter config shape, Atlassian tool names and
Playwright flags change between releases. Run `python -m lab.tools_online` first: it lists the real
Atlassian tools and how the gate classifies each as READ vs WRITE. If a write is misclassified
(names/fields differ), adjust `split_tools` in `lab/guards.py` **before** any live publish.

Reset between groups: `python tools/reset_lab.py`.
