"""Writes each structured result as JSON (for tools) and Markdown (for people)."""
import json

from pydantic import BaseModel

from lab.settings import OUT


def _table(rows: list[dict]) -> str:
    cols = list(rows[0])
    cell = lambda v: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(cell(r[c]).replace("|", "/") for c in cols) + " |" for r in rows]
    return "\n".join(lines)


def save(name: str, result: BaseModel) -> str:
    data = result.model_dump()
    (OUT / f"{name}.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    md = [f"# {name}"]
    for key, value in data.items():
        md.append(f"\n## {key.replace('_', ' ').capitalize()}")
        if isinstance(value, list) and value and isinstance(value[0], dict):
            md.append(_table(value))
        elif isinstance(value, list):
            md += [f"- {v}" for v in value] or ["- none"]
        else:
            md.append(str(value))
    (OUT / f"{name}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return str(OUT / f"{name}.md")


def draft_links(name: str, pairs: list[tuple[str, str, str]]) -> str:
    """Draft link operations as data for approval: [{"from", "to", "type"}]."""
    path = OUT / f"{name}.json"
    path.write_text(json.dumps([{"from": a, "to": b, "type": t} for a, b, t in pairs], indent=2))
    return str(path)
