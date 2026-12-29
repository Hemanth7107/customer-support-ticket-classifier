"""Gradio web interface for Customer Support Ticket Classifier.

Start locally with:
    uv run python -m ticket_classifier.ui
"""

import gradio as gr
from pydantic import ValidationError

from ticket_classifier.pipeline import stream_ticket
from ticket_classifier.schemas import (
    MAX_RESPONSE_DRAFT_LENGTH,
    MAX_TICKET_ID_LENGTH,
    MAX_TICKET_TEXT_LENGTH,
)


def classify_ticket_ui(ticket_id: str, channel: str, ticket_text: str):
    if not ticket_text or not ticket_text.strip():
        raise gr.Error("Please enter a customer support ticket message first.")

    try:
        yield from stream_ticket(
            {
                "ticket_id": ticket_id or "TCK-0000",
                "channel": channel or "email",
                "ticket_text": ticket_text,
            },
            config={"metadata": {"langfuse_tags": ["gradio", channel or "email"]}},
        )
    except RuntimeError as error:
        raise gr.Error(str(error)) from error
    except ValidationError as error:
        raise gr.Error(
            "Ticket validation failed. Check the ticket fields and try again."
        ) from error


demo = gr.Interface(
    fn=classify_ticket_ui,
    inputs=[
        gr.Textbox(
            label="Ticket ID",
            value="TCK-2001",
            placeholder="e.g. TCK-2001",
            max_length=MAX_TICKET_ID_LENGTH,
        ),
        gr.Dropdown(
            label="Channel",
            choices=["email", "chat", "web", "phone"],
            value="email",
        ),
        gr.Textbox(
            label="Ticket Text",
            lines=4,
            placeholder="Paste the customer support message here...",
            max_length=MAX_TICKET_TEXT_LENGTH,
        ),
    ],
    outputs=[
        gr.JSON(label="Classified Ticket (Exact Output Schema)"),
        gr.Textbox(
            label="Response Draft",
            lines=5,
            max_length=MAX_RESPONSE_DRAFT_LENGTH,
        ),
    ],
    title="Customer Support Ticket Classifier",
    description=(
        "Automatically classifies incoming support tickets into Category, Priority, "
        "Routing Queue, and generates a grounded Response Draft."
    ),
    examples=[
        [
            "TCK-2001",
            "email",
            "I was charged twice for my subscription. Please fix this immediately.",
        ],
        [
            "TCK-2002",
            "chat",
            "How do I reset my password?",
        ],
        [
            "TCK-2003",
            "web",
            "Something is wrong",
        ],
        [
            "TCK-2004",
            "email",
            "Our production dashboard is returning 500 Internal Server Error and nobody on the team can log in.",
        ],
    ],
    cache_examples=False,  # Do not call Gemini at startup
    flagging_mode="never",
)


if __name__ == "__main__":
    demo.launch()
