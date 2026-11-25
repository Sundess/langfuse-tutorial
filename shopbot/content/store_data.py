"""Fake store data the agent's tools read from. Deterministic on purpose:
fixed data makes it possible to write datasets with known correct answers."""

ORDERS = {
    "A1001": {
        "item": "Wireless Earbuds Pro",
        "price": 129.99,
        "status": "delivered",
        "ordered": "2026-11-02",
        "delivered": "2026-11-06",
    },
    "A1002": {
        "item": "USB-C Hub 7-in-1",
        "price": 49.50,
        "status": "shipped",
        "ordered": "2026-11-18",
        "eta": "2026-11-27",
        "carrier": "DHL",
    },
    "A1003": {"item": "Mechanical Keyboard", "price": 89.00, "status": "processing", "ordered": "2026-11-23"},
    "A1004": {
        "item": "4K Webcam",
        "price": 74.25,
        "status": "delivered",
        "ordered": "2026-09-01",
        "delivered": "2026-09-05",
    },
    "A1005": {
        "item": "Laptop Stand",
        "price": 35.00,
        "status": "cancelled",
        "ordered": "2026-11-10",
        "refunded": True,
    },
}

KNOWLEDGE_BASE = [
    {
        "id": "kb-returns",
        "title": "Return policy",
        "text": "Items can be returned within 30 days of delivery for a full refund. "
        "Items must be unused and in original packaging. Return shipping is free.",
    },
    {
        "id": "kb-shipping",
        "title": "Shipping times",
        "text": "Standard shipping takes 3-5 business days. Express shipping takes 1-2 "
        "business days and costs $9.99. Orders over $50 ship free.",
    },
    {
        "id": "kb-warranty",
        "title": "Warranty",
        "text": "All electronics have a 1-year manufacturer warranty covering defects. "
        "Accidental damage is not covered.",
    },
    {
        "id": "kb-payment",
        "title": "Payment methods",
        "text": "We accept Visa, Mastercard, PayPal and Apple Pay. We do not accept "
        "cryptocurrency or cash on delivery.",
    },
    {
        "id": "kb-cancel",
        "title": "Cancelling an order",
        "text": "Orders can be cancelled free of charge while their status is 'processing'. "
        "Once shipped, an order must be returned instead.",
    },
]

TODAY = "2026-11-25"
RETURN_WINDOW_DAYS = 30
