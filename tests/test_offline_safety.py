"""Model-free checks of the safety stack and data (run any time: pytest tests/test_offline_safety.py)."""
import json
from types import SimpleNamespace

from lab import guards, schemas
from lab.settings import DATA


def _req(name, args):
    return SimpleNamespace(tool_call={"name": name, "args": args, "id": "t1"})


def test_unapproved_write_is_blocked(tmp_path, monkeypatch):
    monkeypatch.setattr(guards, "APPROVED", tmp_path)
    monkeypatch.setattr(guards, "USED", tmp_path / "used.log")
    g = guards.GuardMiddleware({"jira_create_issue"})
    msg = g._check(_req("jira_create_issue", {"summary": "Anything"}))
    assert msg is not None and "BLOCKED" in msg.content


def test_approved_write_passes_once(tmp_path, monkeypatch):
    monkeypatch.setattr(guards, "APPROVED", tmp_path)
    monkeypatch.setattr(guards, "USED", tmp_path / "used.log")
    (tmp_path / "S2.json").write_text(json.dumps([{"id": "S2:x:run1", "match": ["Exact summary"]}]))
    g = guards.GuardMiddleware({"jira_create_issue"})
    assert g._check(_req("jira_create_issue", {"summary": "Exact summary"})) is None
    assert "BLOCKED" in g._check(_req("jira_create_issue", {"summary": "Exact summary"})).content


def test_browser_allow_list():
    g = guards.GuardMiddleware(set())
    assert "BLOCKED" in g._check(_req("browser_navigate", {"url": "https://example.com"})).content
    assert g._check(_req("browser_navigate", {"url": "http://localhost:5173/late-checkout"})) is None


def test_generic_execute_tools_count_as_writes():
    assert guards.can_write("execute") and guards.can_write("jira_create_issue")
    assert not guards.can_write("search") and not guards.can_write("getJiraIssue")


def test_trace_schema_rejects_forced_links():
    import pytest
    with pytest.raises(Exception):
        schemas.TraceRow(defect="X", origin="FR-1", confidence=30, root_cause="Ambiguous",
                         reason="r", action="a")


def test_planted_data_counts():
    import csv
    assert len(list((DATA / "legacy").glob("*.md"))) == 8
    rows = list(csv.DictReader(open(DATA / "defects" / "defects.csv", encoding="utf-8")))
    assert len(rows) == 15 and sum(r["category"] == "Missing Requirement" for r in rows) == 6
    assert len(list(csv.DictReader(open(DATA / "reference-stories.csv", encoding="utf-8")))) == 12
