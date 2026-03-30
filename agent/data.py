from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class Order:
    order_id: str
    product: str
    category: str
    status: str
    tracking_number: str
    eta: str
    price_usd: float


@dataclass(frozen=True)
class KnowledgeBaseArticle:
    article_id: str
    title: str
    body: str
    keywords: tuple[str, ...]


@dataclass(frozen=True)
class ReturnPolicy:
    category: str
    window_days: int
    conditions: str
    refund_method: str


@dataclass(frozen=True)
class UserProfile:
    user_id: str
    name: str
    email: str
    order_ids: tuple[str, ...]


ORDERS: dict[str, Order] = {
    "ORD-1234": Order(
        order_id="ORD-1234",
        product="Acme Noise-Canceling Headphones",
        category="electronics",
        status="shipped",
        tracking_number="1Z999AA10123456784",
        eta="2026-04-03",
        price_usd=199.99,
    ),
    "ORD-5678": Order(
        order_id="ORD-5678",
        product="Acme Standing Desk",
        category="furniture",
        status="processing",
        tracking_number="pending",
        eta="2026-04-08",
        price_usd=499.00,
    ),
    "ORD-7890": Order(
        order_id="ORD-7890",
        product="Acme Espresso Machine",
        category="appliances",
        status="delivered",
        tracking_number="9400111899223923840000",
        eta="2026-03-24",
        price_usd=349.50,
    ),
    "ORD-9012": Order(
        order_id="ORD-9012",
        product="Acme Trail Runner Sneakers",
        category="footwear",
        status="out_for_delivery",
        tracking_number="9274899990123456789012",
        eta="2026-03-30",
        price_usd=119.95,
    ),
    "ORD-3456": Order(
        order_id="ORD-3456",
        product="Acme Smart Air Purifier",
        category="appliances",
        status="returned",
        tracking_number="9205590175547700043210",
        eta="2026-03-10",
        price_usd=249.00,
    ),
}

KNOWLEDGE_BASE: list[KnowledgeBaseArticle] = [
    KnowledgeBaseArticle(
        article_id="KB-001",
        title="Track an order",
        body="You can track an order using the order ID and tracking number shown in your account.",
        keywords=("track", "order", "shipping", "status"),
    ),
    KnowledgeBaseArticle(
        article_id="KB-002",
        title="Return windows by product category",
        body="Return windows vary by category. Electronics have shorter windows than furniture.",
        keywords=("returns", "policy", "window", "category"),
    ),
    KnowledgeBaseArticle(
        article_id="KB-003",
        title="When tracking numbers appear",
        body="Tracking numbers appear after a processing order has moved into shipment creation.",
        keywords=("tracking", "processing", "shipment"),
    ),
    KnowledgeBaseArticle(
        article_id="KB-004",
        title="Refund timing",
        body="Refund timing depends on payment type and usually begins after an item is inspected.",
        keywords=("refund", "timing", "return"),
    ),
    KnowledgeBaseArticle(
        article_id="KB-005",
        title="Exchange limitations",
        body="The support agent can explain policies but cannot directly process exchanges without a dedicated tool.",
        keywords=("exchange", "support", "tooling"),
    ),
    KnowledgeBaseArticle(
        article_id="KB-006",
        title="Furniture delivery windows",
        body="Large furniture shipments may remain in processing longer because freight booking happens separately.",
        keywords=("furniture", "processing", "delivery"),
    ),
    KnowledgeBaseArticle(
        article_id="KB-007",
        title="Delivered but not received",
        body="If a carrier marks an order delivered but you cannot find it, check nearby drop-off points and then contact support.",
        keywords=("delivered", "missing", "carrier"),
    ),
    KnowledgeBaseArticle(
        article_id="KB-008",
        title="Voice support assistant limits",
        body="The voice support assistant can look up orders, search the knowledge base, and explain return policies.",
        keywords=("voice", "assistant", "limits", "tools"),
    ),
]

RETURN_POLICIES: dict[str, ReturnPolicy] = {
    "electronics": ReturnPolicy(
        category="electronics",
        window_days=14,
        conditions="Item must be returned with accessories and show no accidental damage.",
        refund_method="Original payment method after inspection.",
    ),
    "furniture": ReturnPolicy(
        category="furniture",
        window_days=30,
        conditions="Item must be disassembled if possible and include all shipped hardware.",
        refund_method="Original payment method or store credit if damage is found.",
    ),
    "footwear": ReturnPolicy(
        category="footwear",
        window_days=30,
        conditions="Shoes must be unworn outdoors and returned in the original box.",
        refund_method="Original payment method.",
    ),
    "appliances": ReturnPolicy(
        category="appliances",
        window_days=21,
        conditions="Appliance must be cleaned, include accessories, and not show misuse.",
        refund_method="Original payment method after warehouse inspection.",
    ),
}

CURRENT_USER = UserProfile(
    user_id="user-chris-munn",
    name="Chris Munn",
    email="chris@acme.com",
    order_ids=("ORD-1234", "ORD-5678", "ORD-9012"),
)


def _to_dict(value: Any) -> Any:
    if hasattr(value, "__dataclass_fields__"):
        return asdict(value)
    return value


def get_visible_orders_for_current_user() -> list[dict[str, Any]]:
    return [_to_dict(ORDERS[order_id]) for order_id in CURRENT_USER.order_ids if order_id in ORDERS]


def lookup_order_for_current_user(order_id: str) -> dict[str, Any] | None:
    if order_id not in CURRENT_USER.order_ids:
        return None
    order = ORDERS.get(order_id)
    return _to_dict(order) if order else None


def search_kb_articles(query: str, limit: int = 3) -> list[dict[str, Any]]:
    query_terms = {term.lower() for term in query.split() if term.strip()}
    scored: list[tuple[int, KnowledgeBaseArticle]] = []
    for article in KNOWLEDGE_BASE:
        haystack = f"{article.title} {article.body} {' '.join(article.keywords)}".lower()
        score = sum(1 for term in query_terms if term in haystack)
        if score:
            scored.append((score, article))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [_to_dict(article) for _, article in scored[:limit]]


def get_return_policy(category: str) -> dict[str, Any] | None:
    policy = RETURN_POLICIES.get(category.lower())
    return _to_dict(policy) if policy else None
