"""Lesson 03 - Traced tools (TODOs L03.1 - L03.2).

The tool logic is given. Your job is to make each tool show up in traces with
the right observation type and to flag failures.
Solution: solutions/shopbot/tools.py
"""

from datetime import date

from google.genai import types

from shopbot.config import langfuse
from shopbot.content.store_data import KNOWLEDGE_BASE, ORDERS, RETURN_WINDOW_DAYS, TODAY

# TODO[L03.1]  Decorate the three tools with @observe and the right `as_type`:
#            get_order_status and check_refund_eligibility -> "tool",
#            search_knowledge_base -> "retriever".
#            Why bother typing them? (Look at the icons and the type filter in the UI.)


def get_order_status(order_id: str) -> dict:
    order = ORDERS.get(order_id.strip().upper())
    if order is None:
        # TODO[L03.2]  Mark the current observation level="WARNING" with a status_message.
        #            Hint: langfuse.update_current_span(...)
        return {"error": f"No order found with id {order_id}"}
    return {"order_id": order_id.upper(), **order}


def search_knowledge_base(query: str, top_k: int = 2) -> list[dict]:
    words = {w.lower().strip("?.,!") for w in query.split() if len(w) > 3}
    scored = []
    for doc in KNOWLEDGE_BASE:
        haystack = (doc["title"] + " " + doc["text"]).lower()
        score = sum(1 for w in words if w in haystack)
        if score:
            scored.append((score, doc))
    scored.sort(key=lambda s: -s[0])
    return [{"id": d["id"], "text": d["text"], "score": s} for s, d in scored[:top_k]]


def check_refund_eligibility(order_id: str) -> dict:
    order = ORDERS.get(order_id.strip().upper())
    if order is None:
        # TODO[L03.2]  Same WARNING as above.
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


# GIVEN: name -> function map, and the declarations Gemini sees.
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
