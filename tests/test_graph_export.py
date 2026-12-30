"""Unit tests for graph export helpers (no external services required)."""
from __future__ import annotations

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from graph_export import export_graph_json, export_graph_mermaid  # noqa: E402


class TestGraphExport(unittest.TestCase):
    def test_empty_graph(self) -> None:
        self.assertEqual(
            json.loads(export_graph_json({})),
            {"entities": [], "relationships": []},
        )
        mermaid = export_graph_mermaid({"entities": [], "relationships": []})
        self.assertIn("flowchart LR", mermaid)
        self.assertIn("No graph data found", mermaid)

    def test_json_roundtrip(self) -> None:
        graph = {
            "entities": [{"name": "Acme", "label": "ORG"}],
            "relationships": [{"source": "Jane", "type": "REPORTED", "target": "Acme", "evidence": "e1"}],
        }
        self.assertEqual(json.loads(export_graph_json(graph)), graph)

    def test_mermaid_escapes_and_handles_collisions(self) -> None:
        graph = {
            "entities": [
                {"name": 'A "1"', "label": "ORG"},
                {"name": "A-1", "label": "ORG"},
            ],
            "relationships": [
                {"source": 'A "1"', "type": "LINKS|TO", "target": "New\nNode"},
            ],
        }
        out = export_graph_mermaid(graph)
        lines = out.splitlines()
        self.assertEqual(lines[0], "flowchart LR")
        # Three distinct nodes: n0, n1, n2 (no ID collision)
        self.assertIn('n0["A \'1\' (ORG)"]', out)
        self.assertIn('n1["A-1 (ORG)"]', out)
        self.assertIn('n2["New Node"]', out)
        self.assertIn('n0 -->|"LINKS/TO"| n2', out)


if __name__ == "__main__":
    unittest.main()
