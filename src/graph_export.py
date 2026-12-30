"""Export a document's Neo4j knowledge graph as JSON or Mermaid flowchart."""
from __future__ import annotations

import json
from typing import Any


def _escape_mermaid(text: str) -> str:
    return (
        str(text)
        .replace("\\", "\\\\")
        .replace('"', "'")
        .replace("\r", " ")
        .replace("\n", " ")
    )


def export_graph_json(graph: dict[str, Any]) -> str:
    """Serialize {"entities": [...], "relationships": [...]} as formatted JSON."""
    payload = {
        "entities": list(graph.get("entities") or []),
        "relationships": list(graph.get("relationships") or []),
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def export_graph_mermaid(graph: dict[str, Any]) -> str:
    """Render {"entities": [...], "relationships": [...]} as a Mermaid flowchart."""
    entities = list(graph.get("entities") or [])
    relationships = list(graph.get("relationships") or [])

    if not entities and not relationships:
        return "flowchart LR\n    empty[\"No graph data found\"]"

    node_ids: dict[str, str] = {}
    lines = ["flowchart LR"]

    def ensure_node(name: str, label: str = "") -> str:
        if name not in node_ids:
            node_id = f"n{len(node_ids)}"
            node_ids[name] = node_id
            display = f"{name} ({label})" if label else name
            lines.append(f'    {node_id}["{_escape_mermaid(display)}"]')
        return node_ids[name]

    for ent in entities:
        name = str(ent.get("name") or "").strip()
        if name:
            ensure_node(name, str(ent.get("label") or "").strip())

    for rel in relationships:
        src = str(rel.get("source") or "").strip()
        tgt = str(rel.get("target") or "").strip()
        if not src or not tgt:
            continue
        rel_type = _escape_mermaid(str(rel.get("type") or "RELATED_TO").strip()).replace("|", "/")
        lines.append(f'    {ensure_node(src)} -->|"{rel_type}"| {ensure_node(tgt)}')

    return "\n".join(lines)
