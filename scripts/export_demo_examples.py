from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    examples = [
        "Where is order ORD-1234?",
        "What's your return policy for footwear?",
        "How do I track an order that's still processing?",
    ]
    print(json.dumps({"examples": examples}, indent=2))


if __name__ == "__main__":
    main()
