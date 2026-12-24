"""Section 8.3 · Supervisor agent (additional activity). Adapt and test before use.
A supervisor whose tools are the analysis agents. It never receives a write tool:
publishing stays a separate, approved step (python -m lab.cli publish ...).
Run: python -m lab.supervisor "late checkout" """
import asyncio
import sys
import uuid

from langchain.agents import create_agent
from langchain.tools import tool

from lab import schemas, settings
from lab import tools_local as L
from lab.factory import build_agent


async def _run(stage: str, schema, content: str) -> str:
    agent = build_agent(stage, L.TOOLS[stage.replace("_", "-")], schema)
    r = await agent.ainvoke({"messages": [{"role": "user", "content": content}]},
                            {"configurable": {"thread_id": uuid.uuid4().hex}})
    return r["structured_response"].model_dump_json()


@tool
async def run_discovery(topic: str) -> str:
    """Research a topic in the legacy documents. Returns the cited Discovery summary as JSON."""
    return await _run("discover", schemas.Discovery, f"DISCOVER: {topic}")


@tool
async def run_stories(frd_id: str) -> str:
    """Draft team stories for a requirements document. Returns a StoryBatch as JSON. No Jira writes."""
    return await _run("stories", schemas.StoryBatch, f"STORIES: {frd_id}")


@tool
async def run_trace(category: str = "Missing Requirement") -> str:
    """Trace defects of a category to their origin. Returns a TraceReport as JSON. No Jira writes."""
    return await _run("trace", schemas.TraceReport, f"TRACE: {category}")


supervisor = create_agent(
    model=settings.MODEL,
    tools=[run_discovery, run_stories, run_trace],
    system_prompt="Coordinate the analysis stages in order. Report results and open questions; "
                  "never publish and never claim that anything was created in Jira.",
    name="supervisor",
)

if __name__ == "__main__":
    topic = sys.argv[1] if len(sys.argv) > 1 else "late checkout"
    res = asyncio.run(supervisor.ainvoke({"messages": [{"role": "user", "content": topic}]}))
    print(res["messages"][-1].content)
