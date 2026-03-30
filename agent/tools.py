from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter
from typing import Any, Callable

from agent.data import (
    get_return_policy,
    get_visible_orders_for_current_user,
    lookup_order_for_current_user,
    search_kb_articles,
)


ToolHandler = Callable[..., dict[str, Any]]


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]


def list_orders() -> dict[str, Any]:
    orders = get_visible_orders_for_current_user()
    return {"count": len(orders), "orders": orders}


def lookup_order(order_id: str) -> dict[str, Any]:
    order = lookup_order_for_current_user(order_id)
    if order is None:
        return {
            "found": False,
            "message": f'No order found with ID "{order_id}". Please check the order ID and try again.',
        }
    return {"found": True, "order": order}


def search_kb(query: str) -> dict[str, Any]:
    articles = search_kb_articles(query)
    if not articles:
        return {
            "found": False,
            "message": "No relevant articles found. The customer may need human support.",
        }
    return {"found": True, "articles": articles}


def check_return_policy(category: str) -> dict[str, Any]:
    policy = get_return_policy(category)
    if policy is None:
        return {
            "found": False,
            "message": f"No return policy was found for category '{category}'.",
        }
    return {"found": True, "policy": policy}


TOOLS: dict[str, ToolHandler] = {
    "list_orders": list_orders,
    "lookup_order": lookup_order,
    "search_kb": search_kb,
    "check_return_policy": check_return_policy,
}

TOOL_SPECS: list[ToolSpec] = [
    ToolSpec(
        name="list_orders",
        description="List the current user's visible Acme orders.",
        parameters={"type": "object", "properties": {}, "additionalProperties": False},
    ),
    ToolSpec(
        name="lookup_order",
        description="Look up a visible order by order ID.",
        parameters={
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
            "additionalProperties": False,
        },
    ),
    ToolSpec(
        name="search_kb",
        description="Search the Acme support knowledge base.",
        parameters={
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
            "additionalProperties": False,
        },
    ),
    ToolSpec(
        name="check_return_policy",
        description="Check the return policy for a supported category.",
        parameters={
            "type": "object",
            "properties": {"category": {"type": "string"}},
            "required": ["category"],
            "additionalProperties": False,
        },
    ),
]


def get_openai_tool_definitions() -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": spec.name,
                "description": spec.description,
                "parameters": spec.parameters,
            },
        }
        for spec in TOOL_SPECS
    ]


def invoke_tool(name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    if name not in TOOLS:
        raise KeyError(f"Unknown tool: {name}")
    started = perf_counter()
    result = TOOLS[name](**(arguments or {}))
    elapsed_ms = round((perf_counter() - started) * 1000, 2)
    return {
        "tool_name": name,
        "success": True,
        "latency_ms": elapsed_ms,
        "result": result,
    }
