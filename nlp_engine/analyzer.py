import re


def extract_order_code(message: str) -> str | None:
    if not message:
        return None
    # Matches ORD1001, ORD-1001, #ORD1001
    match = re.search(r"\bORD[-_\s]?(\d{3,6})\b", message, re.IGNORECASE)
    if match:
        return f"ORD{match.group(1)}"
    # Matches "order 1005", "order #1005", "order number 1005", "order id 1005"
    num_match = re.search(
        r"\border(?:\s+(?:number|no|id))?[:\s#-]+(\d{3,6})\b",
        message,
        re.IGNORECASE,
    )
    if num_match:
        return f"ORD{num_match.group(1)}"
    return None


def analyze_message(message: str) -> dict:
    raw_text = (message or "").strip()
    cleaned = " ".join(raw_text.lower().split())
    order_code = extract_order_code(raw_text)

    if any(word in cleaned for word in ["human", "agent", "representative", "support ticket", "escalate", "complaint"]):
        intent = "ticket_escalation"
        confidence = 0.90
    elif any(word in cleaned for word in ["refund", "return", "money back", "cancel", "replace"]):
        intent = "refund_request"
        confidence = 0.88
    elif order_code or any(word in cleaned for word in ["order", "track", "tracking", "shipping", "delivery", "where is my"]):
        intent = "order_status"
        confidence = 0.92 if order_code else 0.85
    elif any(word in cleaned for word in ["password", "login", "log in", "account", "sign in", "email", "reset"]):
        intent = "account_help"
        confidence = 0.85
    elif any(word in cleaned for word in ["shipping policy", "delivery time", "return policy", "payment methods", "faq"]):
        intent = "faq_help"
        confidence = 0.84
    elif re.search(r"\b(hi|hello|hey|good morning|good afternoon|good evening)\b", cleaned):
        intent = "greeting"
        confidence = 0.95
    else:
        intent = "general_support"
        confidence = 0.55

    return {
        "cleaned_message": cleaned,
        "intent": intent,
        "confidence": confidence,
        "entities": {
            "order_code": order_code,
        },
    }
