"""Reset the lab to a clean state: restore the offline Jira project and clear out/.
Usage: python tools/reset_lab.py            (asks for confirmation)"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
JIRA = ROOT / "lab-data" / "jira-mock"

if input("Delete everything in out/ and restore the offline Jira project? type YES: ").strip() != "YES":
    sys.exit("Nothing changed.")
shutil.copy(JIRA / "issues.initial.json", JIRA / "issues.json")
for p in OUT.iterdir():
    if p.name == ".gitkeep":
        continue
    shutil.rmtree(p) if p.is_dir() else p.unlink()
(OUT / "approved").mkdir(exist_ok=True)
(OUT / "approved" / ".gitkeep").touch()
print("Lab reset: out/ cleared, jira-mock/issues.json restored.")
