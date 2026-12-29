"""Conditional routing rules for selecting the right response-draft chain."""

from langchain_core.runnables import RunnableBranch

from ticket_classifier.replies import (
    billing_reply_chain,
    billing_reply_stream_chain,
    general_reply_chain,
    general_reply_stream_chain,
    held_reply,
    technical_reply_chain,
    technical_reply_stream_chain,
    vague_reply_chain,
    vague_reply_stream_chain,
)


def clean(label: str) -> str:
    """Normalize LLM label output (e.g., 'Billing.' -> 'billing')."""
    return str(label).lower().strip(" .\"'*\n\t")


def is_injection(x: dict) -> bool:
    return bool(x["guard"].prompt_injection)


def is_urgent_escalation(x: dict) -> bool:
    return bool(x["guard"].urgent_escalation)


def is_vague(x: dict) -> bool:
    return clean(x["clarity"]) == "vague"


def is_billing(x: dict) -> bool:
    return clean(x["category"]) == "billing"


def is_technical(x: dict) -> bool:
    return clean(x["category"]) == "technical"


def make_reply_branch(*, streaming: bool = False) -> RunnableBranch:
    if streaming:
        billing = billing_reply_stream_chain
        technical = technical_reply_stream_chain
        general = general_reply_stream_chain
        vague = vague_reply_stream_chain
    else:
        billing = billing_reply_chain
        technical = technical_reply_chain
        general = general_reply_chain
        vague = vague_reply_chain

    return RunnableBranch(
        (is_injection, held_reply),
        (is_vague, vague),
        (is_billing, billing),
        (is_technical, technical),
        general,
    )


branch = make_reply_branch()
streaming_branch = make_reply_branch(streaming=True)
