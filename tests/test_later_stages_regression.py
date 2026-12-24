"""Section 8.2 · regression evals for Stages 2-4 against the planted answers.
Each test is skipped until its output exists in out/."""
import json
import subprocess
import sys
from pathlib import Path

import pytest


def load(name):
    p = Path("out") / name
    if not p.exists():
        pytest.skip(f"{name} not produced yet")
    return json.loads(p.read_text(encoding="utf-8"))


def test_stage2_validator_passes_and_covers_all_frs():
    load("S2-stories.json")
    r = subprocess.run([sys.executable, "tools/validate_stories.py", "out/S2-stories.json"])
    assert r.returncode == 0


def test_stage2_flags_missing_resort_rule():
    b = load("S2-stories.json")
    assert any("resort" in f.lower() for f in b["flags"])


def test_stage3_finds_all_planted_gaps():
    g = load("S3-gap-report.json")
    text = json.dumps(g).lower()
    for needle in ("18:00", "focus", "reason", "loading", "submit", "padding"):
        assert needle in text, f"planted gap not found: {needle}"


def test_stage4_true_gaps_not_forced():
    t = load("S4-trace.json")
    rows = {r["defect"]: r for r in t["rows"]}
    for key in ("BONVOY-912", "BONVOY-915"):
        assert rows[key]["origin"] is None and rows[key]["root_cause"] == "Not specified"
