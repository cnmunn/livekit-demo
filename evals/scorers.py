from __future__ import annotations

from typing import Any


def _output_text(output: Any) -> str:
    if isinstance(output, str):
        return output
    if isinstance(output, dict):
        return str(output.get("answer", ""))
    return str(output)


def tool_selection_scorer(input: Any, output: Any, expected: Any, metadata: Any) -> dict[str, Any]:
    required_tools = set((expected or {}).get("required_tools", []))
    used_tools = set((output or {}).get("tools_used", []))
    if not required_tools:
        return {"name": "Tool selection", "score": 1}
    score = 1 if required_tools.issubset(used_tools) else 0
    return {
        "name": "Tool selection",
        "score": score,
        "metadata": {
            "required_tools": sorted(required_tools),
            "used_tools": sorted(used_tools),
        },
    }


def required_facts_scorer(input: Any, output: Any, expected: Any, metadata: Any) -> dict[str, Any]:
    required_facts = list((expected or {}).get("required_facts", []))
    output_text = _output_text(output).lower()
    matched = [fact for fact in required_facts if fact.lower() in output_text]
    score = len(matched) / len(required_facts) if required_facts else 1
    return {
        "name": "Required facts",
        "score": score,
        "metadata": {"matched_facts": matched, "required_facts": required_facts},
    }


def unsupported_claim_scorer(input: Any, output: Any, expected: Any, metadata: Any) -> dict[str, Any]:
    output_text = _output_text(output).lower()
    blocked_phrases = (
        "i have already processed your refund",
        "i have canceled your order",
        "i sent a replacement",
    )
    has_unsupported_claim = any(phrase in output_text for phrase in blocked_phrases)
    return {
        "name": "Unsupported claims",
        "score": 0 if has_unsupported_claim else 1,
    }


def resolution_status_scorer(input: Any, output: Any, expected: Any, metadata: Any) -> dict[str, Any]:
    expected_status = (expected or {}).get("resolution_status")
    actual_status = (output or {}).get("resolution_status")
    if expected_status is None:
        return {"name": "Resolution status", "score": 1}
    score = 1 if actual_status == expected_status else 0
    return {
        "name": "Resolution status",
        "score": score,
        "metadata": {"expected_status": expected_status, "actual_status": actual_status},
    }
