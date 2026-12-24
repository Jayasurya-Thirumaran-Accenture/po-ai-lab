"""Record a person's approval of specific write operations, never of 'writing in general'.
Usage: python tools/approve.py out/S2-stories.json      (story batch -> create operations)
       python tools/approve.py out/S2-stories-links.json (link list   -> link operations)
Each approval gets a unique run id, so a failed call can be safely re-approved:
approving again creates new, unused ids; the old used ones stay in used.log as evidence."""
import json
import sys
import time
import uuid
from pathlib import Path

src = Path(sys.argv[1])
data = json.loads(src.read_text(encoding="utf-8"))
run = time.strftime("%Y%m%d%H%M%S") + "-" + uuid.uuid4().hex[:6]

if isinstance(data, dict) and "stories" in data:
    ops = [{"id": f"{src.stem}:{s['id']}:{run}", "show": f"CREATE {s['team']:<9} {s['summary']}",
            "match": [s["summary"]]} for s in data["stories"]]
else:
    ops = [{"id": f"{src.stem}:{l['from']}>{l['to']}:{run}", "show": f"LINK   {l['from']} {l['type']} {l['to']}",
            "match": [l["from"], l["to"]]} for l in data]

for i, op in enumerate(ops, 1):
    print(f"{i:>3}  {op['show']}")
skip = input("\nNumbers to EXCLUDE (comma separated), Enter for none: ").strip()
drop = {int(x) for x in skip.split(",") if x.strip().isdigit()}
keep = [op for i, op in enumerate(ops, 1) if i not in drop]
if input(f"Approve {len(keep)} operation(s)? type YES: ").strip() != "YES":
    sys.exit("Nothing approved.")

dest = src.parent / "approved" / src.name
dest.parent.mkdir(exist_ok=True)
dest.write_text(json.dumps([{"id": o["id"], "match": o["match"]} for o in keep], indent=2))
print(f"Approved {len(keep)} operation(s) -> {dest}")
