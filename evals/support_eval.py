from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from braintrust import Eval
from dotenv import load_dotenv
from openai import OpenAI

from agent.prompt import SYSTEM_PROMPT
from agent.tools import invoke_tool
from evals.scorers import (
    required_facts_scorer,
    resolution_status_scorer,
    tool_selection_scorer,
    unsupported_claim_scorer,
)


ROOT = Path(__file__).resolve().parent.parent


def load_cases() -> list[dict[str, Any]]:
    dataset_path = ROOT / "data" / "eval-dataset.jsonl"
    cases: list[dict[str, Any]] = []
    for line in dataset_path.read_text().splitlines():
        stripped = line.strip()
        if stripped:
            cases.append(json.loads(stripped))
    return cases


def _deterministic_support_task(case_input: dict[str, Any]) -> dict[str, Any]:
    user_text = case_input.get("user_text", "")
    text = user_text.lower()
    tools_used: list[str] = []

    if "order" in text and "ord-" in text:
        order_id = user_text.upper().split("ORD-")[-1][:4]
        tool_result = invoke_tool("lookup_order", {"order_id": f"ORD-{order_id}"})
        tools_used.append("lookup_order")
        payload = tool_result["result"]
        if payload.get("found"):
            order = payload["order"]
            return {
                "answer": f"Order {order['order_id']} is {order['status']} and is expected by {order['eta']}.",
                "tools_used": tools_used,
                "resolution_status": "resolved",
            }

    if "return" in text or "policy" in text:
        for category in ("electronics", "furniture", "footwear", "appliances"):
            if category in text:
                tool_result = invoke_tool("check_return_policy", {"category": category})
                tools_used.append("check_return_policy")
                payload = tool_result["result"]
                if payload.get("found"):
                    policy = payload["policy"]
                    return {
                        "answer": (
                            f"The {category} return window is {policy['window_days']} days. "
                            f"{policy['conditions']}"
                        ),
                        "tools_used": tools_used,
                        "resolution_status": "resolved",
                    }

    if "how" in text or "what" in text:
        tool_result = invoke_tool("search_kb", {"query": user_text})
        tools_used.append("search_kb")
        articles = tool_result["result"]["articles"]
        if articles:
            first = articles[0]
            return {
                "answer": f"{first['title']}: {first['body']}",
                "tools_used": tools_used,
                "resolution_status": "resolved",
            }

    tool_result = invoke_tool("list_orders", {})
    tools_used.append("list_orders")
    return {
        "answer": "I can help with your orders, return policies, or support articles. Which would you like to check?",
        "tools_used": tools_used,
        "resolution_status": "escalated",
    }


def task(case_input: dict[str, Any]) -> dict[str, Any]:
    if os.environ.get("OPENAI_API_KEY"):
        # For v1 we still keep evals runnable without a model call, but if a key is
        # present this hook is where a prompt-based task can be swapped in.
        OpenAI()
    _ = SYSTEM_PROMPT
    return _deterministic_support_task(case_input)


def main() -> None:
    load_dotenv(ROOT / ".env")
    Eval(
        os.environ.get("BRAINTRUST_PROJECT", "livekit-demo"),
        experiment_name="acme-voice-support-eval",
        data=load_cases(),
        task=task,
        scores=[
            tool_selection_scorer,
            required_facts_scorer,
            unsupported_claim_scorer,
            resolution_status_scorer,
        ],
        metadata={"dataset": "acme-voice-eval", "mode": "text-first"},
    )


if __name__ == "__main__":
    main()
