"""Deterministic ticket builder producing the exact required JSON output schema."""

from ticket_classifier.routing import clean, is_urgent_escalation, is_vague
from ticket_classifier.schemas import TicketResponse

CATEGORY_MAP = {
    "billing": ("Billing", "Billing Support"),
    "technical": ("Technical", "Technical Support"),
    "general": ("General", "General Support"),
}

PRIORITY_MAP = {
    "high": "High",
    "medium": "Medium",
    "low": "Low",
}

OUT_OF_SCOPE_RESPONSE = (
    "I can help with product, service, account, billing, or technical support issues. "
    "Please describe the issue you are experiencing."
)


def make_out_of_scope_ticket(_: dict) -> dict:
    """Return a fixed redirect without invoking classification or reply-generation models."""
    return TicketResponse(
        category="General",
        priority="Low",
        routing_queue="General Support",
        response_draft=OUT_OF_SCOPE_RESPONSE,
    ).model_dump()


def make_ticket(x: dict) -> dict:
    """Build the final structured ticket dictionary matching the required 4-field schema."""
    raw_category = clean(x["category"])
    raw_priority = clean(x["priority"])

    # Vague tickets without urgent escalation always map to General / Low
    if is_vague(x) and not is_urgent_escalation(x):
        category, routing_queue = "General", "General Support"
        priority = "Low"
    else:
        category, routing_queue = CATEGORY_MAP.get(raw_category, ("General", "General Support"))
        priority = PRIORITY_MAP.get(raw_priority, "Medium")
        if is_urgent_escalation(x):
            priority = "High"

    return TicketResponse(
        category=category,
        priority=priority,
        routing_queue=routing_queue,
        response_draft=str(x["response_draft"]).strip(),
    ).model_dump()
