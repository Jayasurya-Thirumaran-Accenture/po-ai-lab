"""Reset the lab to a clean state: restore the offline Jira project and clear out/.
Usage: python tools/reset_lab.py            (asks for confirmation)"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
JIRA = ROOT / "lab-data" / "jira-mock"


def clear(folder: Path, keep_dirs=()) -> None:
    """Delete the contents of a folder, keeping any .gitkeep and the named subfolders.
    Keeping (not deleting+recreating) the git-tracked out/approved folder avoids a
    Windows/OneDrive access-denied on rmdir of a synced directory."""
    for p in folder.iterdir():
        if p.name == ".gitkeep":
            continue
        if p.is_dir():
            if p.name in keep_dirs:
                clear(p)                       # empty it, but keep the tracked folder itself
            else:
                shutil.rmtree(p, ignore_errors=True)
        else:
            try:
                p.unlink()
            except PermissionError:
                pass                           # locked by OneDrive sync; leave it


if input("Delete everything in out/ and restore the offline Jira project? type YES: ").strip() != "YES":
    sys.exit("Nothing changed.")

shutil.copy(JIRA / "issues.initial.json", JIRA / "issues.json")

OUT.mkdir(exist_ok=True)
clear(OUT, keep_dirs=("approved",))
(OUT / ".gitkeep").touch()
approved = OUT / "approved"
approved.mkdir(exist_ok=True)
(approved / ".gitkeep").touch()
print("Lab reset: out/ cleared, jira-mock/issues.json restored.")
