from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DATASET_PATH = ROOT / "data" / "eval-dataset.jsonl"


ROWS = [
    {
        "input": {"user_text": "Can you tell me where order ORD-1234 is?"},
        "expected": {
            "required_facts": ["ORD-1234", "shipped"],
            "required_tools": ["lookup_order"],
            "resolution_status": "resolved",
        },
        "metadata": {"intent": "track_order", "category": "order", "multi_turn": False},
    },
    {
        "input": {"user_text": "What's the return policy for electronics?"},
        "expected": {
            "required_facts": ["14 days", "accessories"],
            "required_tools": ["check_return_policy"],
            "resolution_status": "resolved",
        },
        "metadata": {"intent": "return_policy", "category": "policy", "multi_turn": False},
    },
    {
        "input": {"user_text": "How do I track a processing order?"},
        "expected": {
            "required_facts": ["tracking", "processing"],
            "required_tools": ["search_kb"],
            "resolution_status": "resolved",
        },
        "metadata": {"intent": "kb_search", "category": "knowledge", "multi_turn": False},
    },
]


def main() -> None:
    DATASET_PATH.parent.mkdir(parents=True, exist_ok=True)
    with DATASET_PATH.open("w", encoding="utf-8") as handle:
        for row in ROWS:
            handle.write(json.dumps(row) + "\n")


if __name__ == "__main__":
    main()
