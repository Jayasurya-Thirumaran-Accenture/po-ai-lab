"""Mechanical story checks, so human review can focus on meaning.
Usage: python tools/validate_stories.py out/S2-stories.json [--frs 9]   (exit 1 on failure)"""
import json
import re
import sys

STORY = re.compile(r"^As an? .+, I want .+, so that .+", re.I | re.S)
GWT = re.compile(r"^Given .+,? When .+,? Then .+", re.I | re.S)
NEG = re.compile(r"(declin|error|invalid|unavailable|fail|reject|not |cannot|timeout|denied)", re.I)
A11Y = re.compile(r"(keyboard|screen reader|screen-reader|focus|accessible name|WCAG)", re.I)
REF = re.compile(r"[A-Z]+-\d+")


def check(s: dict) -> list[str]:
    errs, ac = [], s.get("acceptance_criteria", [])
    if not STORY.match(s.get("story", "")):
        errs.append("story is not 'As a ..., I want ..., so that ...'")
    if not 3 <= len(ac) <= 6:
        errs.append(f"{len(ac)} acceptance criteria (need 3-6)")
    bad = [i + 1 for i, a in enumerate(ac) if not GWT.match(a)]
    if bad:
        errs.append(f"criteria {bad} are not Given/When/Then")
    if not any(NEG.search(a) for a in ac):
        errs.append("no negative or error path")
    if s.get("team") in ("Front End", "UX") and not any(A11Y.search(a) for a in ac):
        errs.append("UI story has no keyboard or screen-reader criterion")
    est = s.get("estimate", {})
    if est.get("points") not in (1, 2, 3, 5, 8):
        errs.append("points must be 1, 2, 3, 5 or 8 (split anything larger)")
    if not REF.search(str(est.get("reference", ""))):
        errs.append("estimate cites no reference story")
    if not s.get("traces_to"):
        errs.append("traces_to is empty")
    return errs


def main(path: str, frs: int) -> int:
    with open(path, encoding="utf-8") as f:
        batch = json.load(f)
    stories, failed, warnings = batch["stories"], 0, []
    for s in stories:
        errs = check(s)
        if errs:
            failed += 1
            print(f"FAIL {s.get('id')}: " + "; ".join(errs))
        if s.get("estimate", {}).get("confidence") == "L":
            warnings.append(f"{s['id']} has a low-confidence estimate - discuss in refinement")
    traced = {t for s in stories for t in s.get("traces_to", []) if t.startswith("FR-")}
    missing = [f"FR-{i}" for i in range(1, frs + 1) if f"FR-{i}" not in traced]
    print(f"Stories: {len(stories)}   Passed: {len(stories) - failed}   Failed: {failed}")
    print(f"FR coverage: {frs - len(missing)}/{frs}" + (f"  missing: {', '.join(missing)}" if missing else ""))
    for w in warnings:
        print("Warning:", w)
    return 1 if failed or missing else 0


if __name__ == "__main__":
    n = int(sys.argv[sys.argv.index("--frs") + 1]) if "--frs" in sys.argv else 9
    sys.exit(main(sys.argv[1], n))
