"""Agent tools.

Each tool is a plain Python function wrapped in @observe with an observation type.
Langfuse renders `tool`, `retriever`, `agent`, `generation`, ... with different icons
and lets you filter by type, so typing your spans properly pays off in the UI.
"""

from datetime import date

from google.genai import types
from langfuse import observe

from shopbot.config import langfuse
from shopbot.content.store_data import KNOWLEDGE_BASE, ORDERS, RETURN_WINDOW_DAYS, TODAY


@observe(as_type="tool")
def get_order_status(order_id: str) -> dict:
    order = ORDERS.get(order_id.strip().upper())
    if order is None:
        # Mark the observation as a warning: it shows up highlighted in the trace
        # and you can filter traces by level in the UI.
        langfuse.update_current_span(level="WARNING", status_message=f"Unknown order {order_id}")
        return {"error": f"No order found with id {order_id}"}
    return {"order_id": order_id.upper(), **order}


@observe(as_type="retriever")
def search_knowledge_base(query: str, top_k: int = 2) -> list[dict]:
    # Toy keyword retriever. In a real app this would be a vector search, and the
    # retriever observation would show you exactly which chunks reached the LLM.
    words = {w.lower().strip("?.,!") for w in query.split() if len(w) > 3}
    scored = []
    for doc in KNOWLEDGE_BASE:
        haystack = (doc["title"] + " " + doc["text"]).lower()
        score = sum(1 for w in words if w in haystack)
        if score:
            scored.append((score, doc))
    scored.sort(key=lambda s: -s[0])
    return [{"id": d["id"], "text": d["text"], "score": s} for s, d in scored[:top_k]]


@observe(as_type="tool")
def check_refund_eligibility(order_id: str) -> dict:
    order = ORDERS.get(order_id.strip().upper())
    if order is None:
        langfuse.update_current_span(level="WARNING", status_message=f"Unknown order {order_id}")
        return {"eligible": False, "reason": f"No order found with id {order_id}"}
    if order.get("refunded"):
        return {"eligible": False, "reason": "Order was already cancelled and refunded."}
    if order["status"] != "delivered":
        return {
            "eligible": False,
            "reason": f"Order is '{order['status']}', only delivered orders can be returned.",
        }
    days = (date.fromisoformat(TODAY) - date.fromisoformat(order["delivered"])).days
    if days > RETURN_WINDOW_DAYS:
        return {
            "eligible": False,
            "reason": f"Delivered {days} days ago; the return window is {RETURN_WINDOW_DAYS} days.",
        }
    return {
        "eligible": True,
        "refund_amount": order["price"],
        "reason": f"Delivered {days} days ago, within the {RETURN_WINDOW_DAYS}-day window.",
    }


TOOL_FUNCTIONS = {
    "get_order_status": get_order_status,
    "search_knowledge_base": search_knowledge_base,
    "check_refund_eligibility": check_refund_eligibility,
}

_ORDER_ID = {
    "type": "object",
    "properties": {"order_id": {"type": "string", "description": "Order id, e.g. A1001"}},
    "required": ["order_id"],
}

GEMINI_TOOLS = [
    types.Tool(
        function_declarations=[
            types.FunctionDeclaration(
                name="get_order_status",
                description="Look up an order's item, price, status and dates.",
                parameters_json_schema=_ORDER_ID,
            ),
            types.FunctionDeclaration(
                name="search_knowledge_base",
                description="Search store policies (returns, shipping, warranty, payment, cancellation).",
                parameters_json_schema={
                    "type": "object",
                    "properties": {"query": {"type": "string"}},
                    "required": ["query"],
                },
            ),
            types.FunctionDeclaration(
                name="check_refund_eligibility",
                description="Check whether an order can be returned for a refund, and for how much.",
                parameters_json_schema=_ORDER_ID,
            ),
        ]
    )
]
