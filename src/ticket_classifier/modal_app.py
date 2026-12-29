"""Modal cloud deployment for Customer Support Ticket Classifier.

Test in cloud:
    uv run modal run src/ticket_classifier/modal_app.py
    uv run modal run src/ticket_classifier/modal_app.py --ticket-text "How do I reset my password?"

Deploy both FastAPI and Gradio UI:
    uv run modal deploy src/ticket_classifier/modal_app.py
"""

import json

import modal

app = modal.App("ticket-classifier")

# Build container image from pyproject.toml and uv.lock, then bundle local package source
image = (
    modal.Image.debian_slim(python_version="3.11")
    .uv_sync()
    .add_local_python_source("ticket_classifier")
)

# Secret created via: uv run modal secret create app-keys --from-dotenv .env
secrets = [modal.Secret.from_name("app-keys")]


@app.function(image=image, secrets=secrets)
def classify_ticket(
    ticket_text: str,
    ticket_id: str = "TCK-2001",
    channel: str = "email",
) -> dict:
    from ticket_classifier.pipeline import app as ticket_chain

    return ticket_chain.invoke(
        {
            "ticket_id": ticket_id,
            "channel": channel,
            "ticket_text": ticket_text,
        },
        config={"metadata": {"langfuse_tags": ["modal-cli", channel]}},
    )


@app.function(image=image, secrets=secrets)
@modal.asgi_app(requires_proxy_auth=True)
def api():
    from ticket_classifier.api import api as fastapi_app

    return fastapi_app


@app.function(image=image, secrets=secrets, max_containers=1)
@modal.asgi_app()
def ui():
    import gradio as gr
    from fastapi import FastAPI

    from ticket_classifier.ui import demo

    return gr.mount_gradio_app(FastAPI(), demo, path="/")


@app.local_entrypoint()
def main(
    ticket_text: str = "I was charged twice for my subscription. Please fix this immediately.",
    ticket_id: str = "TCK-2001",
    channel: str = "email",
):
    result = classify_ticket.remote(
        ticket_text=ticket_text,
        ticket_id=ticket_id,
        channel=channel,
    )
    print(json.dumps(result, indent=2))
