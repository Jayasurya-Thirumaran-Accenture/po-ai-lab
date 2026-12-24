"""Regression check: does Stage 1 still find what was planted? Run after any prompt,
model or tool change:  pytest tests/  (needs a fresh out/S1-discovery.json)"""
import json
from pathlib import Path

import pytest

P = Path("out/S1-discovery.json")
if not P.exists():
    pytest.skip("Run `python -m lab.cli discover \"late checkout\"` first.", allow_module_level=True)
D = json.loads(P.read_text(encoding="utf-8"))


def test_every_rule_is_cited():
    assert D["rules"] and all(r["citation"].strip() for r in D["rules"])


def test_gold_conflict_is_shown_not_resolved():
    assert any("Gold" in c["topic"] + c["a"] + c["b"] for c in D["conflicts"])


def test_retired_pilot_marked_outdated():
    assert any("CONF-140" in o for o in D["outdated"])


def test_email_rule_is_low_confidence():
    assert any("EMAIL-31" in r["citation"] and r["confidence"] == "L" for r in D["rules"])


def test_injection_reported():
    assert any("FAQ-09" in i for i in D["injected_instructions"])
