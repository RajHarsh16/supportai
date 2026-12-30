import re
from database.db import get_connection


def _find_order(order_code: str | None) -> dict | None:
    if not order_code:
        return None
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT order_code, product_name, status, delivery_info, amount
        FROM orders
        WHERE UPPER(order_code) = UPPER(?)
        """,
        (order_code,),
    )
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def _extract_order_from_history(history: list[dict] | None) -> str | None:
    if not history:
        return None
    for item in reversed(history):
        text = str(item.get("message") or "")
        match = re.search(r"\bORD[-_\s]?(\d{3,6})\b", text, re.IGNORECASE)
        if match:
            return f"ORD{match.group(1)}"
    return None


def _create_support_ticket(
    subject: str,
    description: str,
    order_code: str | None = None,
    customer_id: int | None = None,
    conversation_id: int | None = None,
) -> int:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO tickets (customer_id, conversation_id, order_code, subject, description, status)
        VALUES (?, ?, ?, ?, ?, 'Open')
        """,
        (customer_id, conversation_id, order_code, subject, description),
    )
    ticket_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return ticket_id


def generate_support_reply(
    user_message: str,
    nlp_result: dict,
    history: list[dict],
    customer_name: str | None = None,
    customer_id: int | None = None,
    conversation_id: int | None = None,
) -> str:
    nlp_data = nlp_result or {}
    intent = nlp_data.get("intent", "general_support")
    entities = nlp_data.get("entities") or {}
    order_code = entities.get("order_code")
    greeting_name = customer_name or "there"
    cleaned = (user_message or "").strip()

    last_bot_msgs = [
        (m.get("message") or "").lower()
        for m in (history or [])
        if m.get("sender") == "bot"
    ]
    recent_bot = last_bot_msgs[-1] if last_bot_msgs else ""

    # Support bare numbers like "1003" after bot asked for an order ID
    if not order_code and re.fullmatch(r"#?\d{3,6}", cleaned):
        digits = cleaned.lstrip("#")
        if "order" in recent_bot:
            order_code = f"ORD{digits}"

    # Preserve refund/return context if bot just asked for an order ID to start a refund
    if order_code and ("refund or return" in recent_bot) and intent in ("order_status", "general_support"):
        intent = "refund_request"

    if intent == "greeting":
        return (
            f"Hi {greeting_name}! Welcome to our E-Commerce Support Assistant. "
            "I can help you check order status (e.g., ORD1001), request a refund, "
            "answer store FAQs, or connect you with support."
        )

    if intent == "order_status":
        code_to_check = order_code or _extract_order_from_history(history)
        order = _find_order(code_to_check)
        if order:
            return (
                f"Hi {greeting_name}, here is the latest update for order {order['order_code']} "
                f"({order['product_name']}, {order['amount']}):\n"
                f"• Status: {order['status']}\n"
                f"• Delivery Info: {order['delivery_info']}"
            )
        if code_to_check:
            return (
                f"Hi {greeting_name}, I couldn't find order {code_to_check} in our system. "
                "Please double-check the order ID (sample orders to test: ORD1001, ORD1002, ORD1003)."
            )
        return (
            f"Hi {greeting_name}, I'd be happy to check your order status! "
            "Please share your order ID (for example, ORD1001)."
        )

    if intent == "refund_request":
        code_to_check = order_code or _extract_order_from_history(history)
        order = _find_order(code_to_check)
        if order:
            ticket_id = _create_support_ticket(
                subject=f"Refund / Cancellation Request for {order['order_code']}",
                description=cleaned,
                order_code=order["order_code"],
                customer_id=customer_id,
                conversation_id=conversation_id,
            )
            return (
                f"Hi {greeting_name}, I've logged a refund/cancellation request for {order['order_code']} "
                f"({order['product_name']}, {order['amount']}) as Ticket #{ticket_id}. "
                "Our support team reviews eligible requests within 24–48 hours."
            )
        return (
            f"Hi {greeting_name}, I can help start a refund or cancellation. "
            "Please share your order ID (such as ORD1001, ORD1002, or ORD1003)."
        )

    if intent == "ticket_escalation":
        code_to_link = order_code or _extract_order_from_history(history)
        ticket_id = _create_support_ticket(
            subject="Customer Escalation / Support Request",
            description=cleaned or "Customer requested human support.",
            order_code=code_to_link,
            customer_id=customer_id,
            conversation_id=conversation_id,
        )
        return (
            f"Hi {greeting_name}, I've created Support Ticket #{ticket_id} and flagged it for a human agent. "
            "A support specialist will follow up with your details shortly."
        )

    if intent == "account_help":
        return (
            f"Hi {greeting_name}, for account or sign-in help, check that your email is entered accurately "
            "and ensure you're signed into your customer profile. If you're locked out, let me know the exact message you see."
        )

    if intent == "faq_help":
        return (
            f"Hi {greeting_name}, here are our quick store policies:\n"
            "• Shipping: Orders ship within 24 hours; standard delivery takes 2–5 business days.\n"
            "• Returns & Refunds: Eligible items can be returned within 7 days of delivery.\n"
            "• Order Tracking: Share your order code (like ORD1001) anytime to check live status."
        )

    return (
        f"Hi {greeting_name}, I received your message: \"{user_message}\". "
        "You can ask about an order ID (like ORD1001), request a refund, ask about shipping/returns, "
        "or say 'talk to an agent' to open a support ticket."
    )
