"""Render the trace result as a one-page HTML matrix for the retrospective.
Usage: python tools/trace_report.py [out/S4-trace.json]"""
import html
import json
import sys
from pathlib import Path

src = Path(sys.argv[1] if len(sys.argv) > 1 else "out/S4-trace.json")
data = json.loads(src.read_text(encoding="utf-8"))
rows = data["rows"]
cells = "".join(
    "<tr>" + "".join(f"<td>{html.escape(str(r[k] if r[k] is not None else '—'))}</td>"
                     for k in ("defect", "origin", "confidence", "root_cause", "action")) + "</tr>"
    for r in rows)
dest = src.with_name(src.stem + "-matrix.html")
dest.write_text(
    "<meta charset='utf-8'><title>Traceability matrix</title>"
    "<style>body{font-family:Segoe UI,Arial,sans-serif;margin:24px}td,th{padding:6px 10px;"
    "border:1px solid #d0d7de;text-align:left}th{background:#0d1b2a;color:#fff}</style>"
    "<h1>Requirement → defect traceability</h1>"
    f"<p>{html.escape(data.get('summary', ''))}</p>"
    "<table style='border-collapse:collapse'><tr><th>Defect</th><th>Origin</th><th>Conf %</th>"
    f"<th>Root cause</th><th>Action</th></tr>{cells}</table>", encoding="utf-8")
print(f"Wrote {dest}")
