"""Run one stage:  plan -> you approve the plan -> execute -> you approve any write -> save.
  python -m lab.cli discover "late checkout"
  python -m lab.cli verify S1-discovery.json
  python -m lab.cli stories FRD-LCO-001
  python -m lab.cli ux-audit "Request, Confirmation, Declined"
  python -m lab.cli remediate "Confirmed: G1-G5, G7. Intended change: G6"
  python -m lab.cli trace "Missing Requirement"
  python -m lab.cli publish S2-stories.json        (after tools/approve.py)
"""
import argparse
import asyncio
import contextlib
import hashlib
import json
import re
import sys
import time
import uuid

# Print model output as UTF-8 regardless of the console code page. Without this, Windows
# consoles (cp1252) crash with UnicodeEncodeError when a plan or result contains characters
# such as the narrow no-break space (U+202F) that reasoning models often emit.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

from langgraph.types import Command

from lab import render, schemas, settings
from lab import tools_local as L
from lab.factory import build_agent

STAGES = {   # stage: (output schema, output name, plan first?)
    "discover": (schemas.Discovery, "S1-discovery", True),
    "verify":   (schemas.VerifyReport, "S1-verify", False),     # fresh context, no plan
    "stories":  (schemas.StoryBatch, "S2-stories", True),
    "ux-audit": (schemas.GapReport, "S3-gap-report", True),
    "remediate": (schemas.StoryBatch, "S3-remediation", True),
    "trace":    (schemas.TraceReport, "S4-trace", True),
    "publish":  (schemas.Published, "publish-log", False),
}
if settings.DATASET == "capstone":                            # Section 8.1: never overwrite core outputs
    STAGES = {k: (s, re.sub(r"^S(\d)", r"C\1", n), p) for k, (s, n, p) in STAGES.items()}


async def tools_for(stage: str):
    if settings.MODE == "offline":
        return L.TOOLS[stage], L.SYSTEM_TOOL_NAMES
    from lab import tools_online
    return await tools_online.tools_for(stage)


def review(result) -> Command:
    """Human-in-the-loop: show each proposed write and record a decision for it."""
    decisions = []
    for req in result["__interrupt__"][0].value["action_requests"]:
        print(f"\nAPPROVAL NEEDED · {req['name']}\n{json.dumps(req['args'], indent=2)[:1500]}")
        ok = input("Approve this exact call? [y/N] ").strip().lower() == "y"
        decisions.append({"type": "approve"} if ok
                         else {"type": "reject", "message": "Rejected by the reviewer. Do not retry."})
    return Command(resume={"decisions": decisions})


async def invoke(agent, payload, cfg):
    result = await agent.ainvoke(payload, cfg)
    while "__interrupt__" in result:
        result = await agent.ainvoke(review(result), cfg)
    return result


def _usage():
    """Section 8.5 / 10.1 · lifecycle 6: token usage per run, if this langchain_core has it."""
    try:
        from langchain_core.callbacks import get_usage_metadata_callback
        return get_usage_metadata_callback()
    except ImportError:
        return contextlib.nullcontext()


def _log_run(stage: str, seconds: float, usage) -> None:
    """Append one row per run to out/run-log.csv (raw data for an observability dashboard)."""
    prompt = (settings.ROOT / "lab" / "prompts" / f"{stage.replace('-', '_')}.md").read_bytes()
    meta = getattr(usage, "usage_metadata", {}) or {}
    tin = sum(v.get("input_tokens", 0) for v in meta.values())
    tout = sum(v.get("output_tokens", 0) for v in meta.values())
    log = settings.OUT / "run-log.csv"
    new = not log.exists()
    with log.open("a", encoding="utf-8") as f:
        if new:
            f.write("time,stage,dataset,model,prompt_version,input_tokens,output_tokens,seconds\n")
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')},{stage},{settings.DATASET},{settings.MODEL},"
                f"{hashlib.sha256(prompt).hexdigest()[:8]},{tin},{tout},{seconds:.1f}\n")


async def run(stage: str, arg: str) -> None:
    schema, out_name, plan_first = STAGES[stage]
    tools, system_names = await tools_for(stage)
    task = f"{stage.upper()}: {arg}"
    started = time.time()
    with _usage() as usage:
        if plan_first:
            planner = build_agent(stage.replace("-", "_"), tools, None, system_names)
            plan = await invoke(planner, {"messages": [{"role": "user", "content":
                f"{task}\nPLAN ONLY. List the documents, tools, states and steps you will use and why. "
                "You may list or search, but do not produce the final output."}]},
                {"configurable": {"thread_id": uuid.uuid4().hex}})
            plan_text = plan["messages"][-1].content
            print("\n" + plan_text)
            edits = input("\nEnter = approve plan, or type corrections: ").strip()
            (settings.OUT / f"{out_name}-plan.md").write_text(
                plan_text + f"\n\nReviewer edits: {edits or 'none'}\n", encoding="utf-8")
            task += f"\n\nAPPROVED PLAN:\n{plan_text}\nREVIEWER CORRECTIONS: {edits or 'none'}\nExecute the plan."
        agent = build_agent(stage.replace("-", "_"), tools, schema, system_names)
        result = await invoke(agent, {"messages": [{"role": "user", "content": task}]},
                              {"configurable": {"thread_id": uuid.uuid4().hex}})   # new thread per run
    _log_run(stage, time.time() - started, usage)
    if "structured_response" not in result:
        print("No structured result: the run stopped early (budget reached or rejected). See the messages above.")
        return
    print("Saved", render.save(out_name, result["structured_response"]))
    if stage == "trace" and (settings.OUT / "keymap.json").exists():
        keys = json.loads((settings.OUT / "keymap.json").read_text())
        pairs = [(r.defect, keys[sid], "relates to") for r in result["structured_response"].rows
                 if r.origin and r.confidence >= 50
                 for sid in re.findall(r"S\d-[A-Z]+-\d+", r.origin) if sid in keys]
        if pairs:
            print("Drafted", render.draft_links(out_name.replace("trace", "links"), pairs),
                  "→ approve it, then publish it")
    if stage == "publish":
        keys = {c.lab_id: c.key for c in result["structured_response"].created}
        if keys:
            km = settings.OUT / "keymap.json"                      # merge, never overwrite
            km.write_text(json.dumps({**(json.loads(km.read_text()) if km.exists() else {}), **keys}, indent=2))
            batch = json.loads((settings.OUT / arg).read_text(encoding="utf-8"))
            stories = batch.get("stories", []) if isinstance(batch, dict) else []
            pairs = [(keys[s["id"]], keys[b], "blocks") for s in stories
                     for b in s["dependencies"]["blocks"] if s["id"] in keys and b in keys]
            if pairs:
                print("Drafted", render.draft_links(arg.replace(".json", "-links"), pairs),
                      "→ approve it, then: python -m lab.cli publish", arg.replace(".json", "-links.json"))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Bonvoy PO/SM/Analyst LangChain lab")
    p.add_argument("stage", choices=STAGES)
    p.add_argument("arg")
    a = p.parse_args()
    asyncio.run(run(a.stage, a.arg))
