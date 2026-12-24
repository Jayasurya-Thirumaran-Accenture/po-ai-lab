"""Online tools: Atlassian Rovo MCP (API token), Playwright MCP (local browser) and a
read-only Figma REST tool. A custom LangChain agent is not a Figma MCP catalog client,
so design values are read through the Figma REST API instead.
VERIFY IN YOUR SANDBOX: the MCPAdapter config shape, Atlassian tool names and Playwright
flags change between releases. Print the tool names once before relying on the gate."""
import base64
import os

import httpx
from langchain.mcp import MCPAdapter          # beta in langchain[mcp]; check the version you pinned
from langchain.tools import tool

from lab import tools_local as L
from lab.guards import split_tools
from lab.settings import OUT


def atlassian_config() -> dict:
    cred = f"{os.environ['ATLASSIAN_EMAIL']}:{os.environ['ATLASSIAN_API_TOKEN']}"
    auth = "Basic " + base64.b64encode(cred.encode()).decode()
    return {"mcpServers": {"atlassian": {"url": "https://mcp.atlassian.com/v2/mcp",
                                         "headers": {"Authorization": auth}}}}


PLAYWRIGHT = {"mcpServers": {"playwright": {
    "command": "npx",
    # Pin the version your trainer tested instead of @latest before a session.
    "args": ["-y", "@playwright/mcp@latest", "--headless", "--isolated",
             "--output-dir", str(OUT / "S3-shots")]}}}


async def mcp_tools(config: dict) -> list:
    async with MCPAdapter(config) as adapter:      # tools stay usable after the context exits
        return await adapter.list_tools()


def _hex(paint: dict) -> str:
    c = paint.get("color", {})
    return "#" + "".join(f"{round(c.get(k, 0) * 255):02X}" for k in "rgb")


def _walk(node: dict, depth: int = 0, out: list | None = None) -> list:
    out = [] if out is None else out
    item = {"name": node.get("name"), "type": node.get("type")}
    if node.get("characters"):
        item["text"] = node["characters"]
    fills = [f for f in node.get("fills", []) if f.get("type") == "SOLID"]
    if fills:
        item["fill"] = _hex(fills[0])
    for k in ("paddingLeft", "paddingTop", "itemSpacing", "cornerRadius", "fontSize"):
        if k in node or k in node.get("style", {}):
            item[k] = node.get(k, node.get("style", {}).get(k))
    if node.get("boundVariables"):
        item["variables"] = list(node["boundVariables"])
    out.append(item)
    if depth < 6:
        for child in node.get("children", []):
            _walk(child, depth + 1, out)
    return out


@tool
async def get_figma_frame(node_id: str) -> list[dict]:
    """READ-ONLY. Design values of one approved Figma frame (fills, spacing, text, variables)."""
    async with httpx.AsyncClient(timeout=30) as client:          # non-blocking inside the async agent
        r = await client.get(f"https://api.figma.com/v1/files/{os.environ['FIGMA_FILE_KEY']}/nodes",
                             params={"ids": node_id},
                             headers={"X-Figma-Token": os.environ["FIGMA_TOKEN"]})
    r.raise_for_status()
    return _walk(r.json()["nodes"][node_id]["document"])


async def tools_for(stage: str):
    """Return (tools, system tool names) for one stage, read-only unless stage == publish."""
    atl = await mcp_tools(atlassian_config()) if stage != "ux-audit" else []
    reads, writes = split_tools(atl)
    names = {t.name for t in atl}
    if stage == "ux-audit":
        return [get_figma_frame, *await mcp_tools(PLAYWRIGHT)], names
    if stage == "publish":
        return [L.read_output, *reads, *writes], names
    local = {"stories": [L.read_doc, L.read_output, L.read_reference_stories],
             "remediate": [L.read_output, L.read_reference_stories],
             "trace": [L.read_doc, L.read_output], "verify": [L.read_output]}.get(stage, [])
    return [*reads, *local], names


if __name__ == "__main__":       # python -m lab.tools_online  -> list tools and how the gate classifies them
    import asyncio

    async def _show():
        tools = await mcp_tools(atlassian_config())
        reads, writes = split_tools(tools)
        print("READ :", sorted(t.name for t in reads))
        print("WRITE:", sorted(t.name for t in writes))
    asyncio.run(_show())
