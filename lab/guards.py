"""Deterministic guardrails. They run in code on every tool call, whatever the model decides."""
import json
import re
from urllib.parse import urlparse

from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import ToolMessage

from lab.settings import APPROVED

WRITE = re.compile(r"(create|update|edit|transition|link|comment|delete|add|move|publish)", re.I)
# Generic "execute"-style tools can perform any action, so they are treated as write-capable:
# analysis stages never receive them and every call goes through the gate and the human prompt.
GENERIC = re.compile(r"(execute|invoke|call_tool|run_action)", re.I)
USED = APPROVED / "used.log"
ALLOWED_HOSTS = {"localhost", "127.0.0.1"}


def can_write(name: str) -> bool:
    return bool(WRITE.search(name) or GENERIC.search(name))


def is_write(name: str, args: dict) -> bool:
    inner = str(args.get("toolName") or args.get("tool") or "")   # generic "execute"-style tools
    return bool(can_write(name) or WRITE.search(inner))


def split_tools(tools: list) -> tuple[list, list]:
    """Least privilege: analysis agents get read tools; only publish gets write tools."""
    return ([t for t in tools if not can_write(t.name)],
            [t for t in tools if can_write(t.name)])


def find_approval(args: dict) -> str | None:
    flat = json.dumps(args, ensure_ascii=False)
    used = set(USED.read_text(encoding="utf-8").split()) if USED.exists() else set()
    for f in sorted(APPROVED.glob("*.json")):
        for op in json.loads(f.read_text(encoding="utf-8")):
            if op["id"] not in used and all(m in flat for m in op["match"]):
                return op["id"]
    return None


class GuardMiddleware(AgentMiddleware):
    """1) Jira/Confluence writes need a matching, unused approval (one use each).
    2) The browser may only open the local lab app."""

    def __init__(self, system_tool_names: set[str]):
        super().__init__()
        self.system_tool_names = system_tool_names

    def _check(self, request):
        call = request.tool_call
        name, args = call["name"], call.get("args") or {}
        if name == "browser_navigate":
            host = urlparse(str(args.get("url", ""))).hostname
            if host not in ALLOWED_HOSTS:
                return self._block(call, f"navigation to {host} is not allowed; lab app only.")
        if name in self.system_tool_names and is_write(name, args):
            op = find_approval(args)
            if op is None:
                return self._block(call, "no matching, unused approval. Run tools/approve.py first.")
            with USED.open("a", encoding="utf-8") as log:       # consumed before the call: no replay
                log.write(op + "\n")
        return None

    @staticmethod
    def _block(call, why: str) -> ToolMessage:
        return ToolMessage(content=f"BLOCKED: {why}", tool_call_id=call["id"],
                           name=call["name"], status="error")

    def wrap_tool_call(self, request, handler):
        return self._check(request) or handler(request)

    async def awrap_tool_call(self, request, handler):
        return self._check(request) or await handler(request)
