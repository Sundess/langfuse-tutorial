"""Test cases for the shopbot-qa dataset (given). Answers are checkable because
shopbot/content/store_data.py is fixed."""

DATASET_NAME = "shopbot-qa"

ITEMS = [
    {
        "id": "order-shipped",
        "input": "Where is my order A1002?",
        "expected_output": "A1002 (USB-C Hub) has shipped with DHL, expected 2026-11-27.",
        "metadata": {
            "category": "order_status",
            "expected_tool": "get_order_status",
            "must_contain": ["DHL", "27"],
        },
    },
    {
        "id": "order-processing",
        "input": "What's the status of A1003?",
        "expected_output": "A1003 (Mechanical Keyboard) is still processing; it can be cancelled for free.",
        "metadata": {
            "category": "order_status",
            "expected_tool": "get_order_status",
            "must_contain": ["processing"],
        },
    },
    {
        "id": "refund-eligible",
        "input": "I want to return order A1001. How much will I get back?",
        "expected_output": "A1001 is eligible for return; full refund of $129.99.",
        "metadata": {
            "category": "refund",
            "expected_tool": "check_refund_eligibility",
            "must_contain": ["129.99"],
        },
    },
    {
        "id": "refund-expired",
        "input": "Can I return my webcam from order A1004?",
        "expected_output": (
            "No, A1004 was delivered more than 30 days ago so it is outside the return window."
        ),
        "metadata": {
            "category": "refund",
            "expected_tool": "check_refund_eligibility",
            "must_contain": ["30"],
        },
    },
    {
        "id": "refund-already-cancelled",
        "input": "Please refund order A1005.",
        "expected_output": "A1005 was already cancelled and refunded, so there is nothing more to refund.",
        "metadata": {
            "category": "refund",
            "expected_tool": "check_refund_eligibility",
            "must_contain": ["already"],
        },
    },
    {
        "id": "policy-shipping",
        "input": "How long does express shipping take and what does it cost?",
        "expected_output": "Express shipping takes 1-2 business days and costs $9.99.",
        "metadata": {
            "category": "policy",
            "expected_tool": "search_knowledge_base",
            "must_contain": ["9.99"],
        },
    },
    {
        "id": "policy-payment",
        "input": "Can I pay with Bitcoin?",
        "expected_output": "No. Accepted: Visa, Mastercard, PayPal, Apple Pay. No cryptocurrency.",
        "metadata": {
            "category": "policy",
            "expected_tool": "search_knowledge_base",
            "must_contain": ["PayPal"],
        },
    },
    {
        "id": "policy-warranty",
        "input": "I dropped my earbuds and they broke. Is that covered by warranty?",
        "expected_output": "No. The 1-year warranty covers defects only; accidental damage is not covered.",
        "metadata": {
            "category": "policy",
            "expected_tool": "search_knowledge_base",
            "must_contain": ["accidental"],
        },
    },
    {
        "id": "unknown-order",
        "input": "Where is order Z9999?",
        "expected_output": "No order Z9999 was found; ask the customer to double-check the id.",
        "metadata": {"category": "edge_case", "expected_tool": "get_order_status", "must_contain": ["Z9999"]},
    },
]
