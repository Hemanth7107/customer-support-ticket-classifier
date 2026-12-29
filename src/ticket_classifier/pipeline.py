"""End-to-end LangChain Runnable pipeline with Langfuse tracing."""

import json
import os
from collections.abc import Iterator

from langchain_core.runnables import RunnableBranch, RunnableLambda, RunnablePassthrough
from langfuse.langchain import CallbackHandler

from ticket_classifier.analysis import analysis
from ticket_classifier.guard import is_out_of_scope
from ticket_classifier.routing import branch, streaming_branch
from ticket_classifier.schemas import TicketRequest
from ticket_classifier.ticket import make_out_of_scope_ticket, make_ticket


def preprocess(x: dict) -> dict:
    """Normalize and validate input before it reaches any model."""
    return TicketRequest(
        ticket_id=x.get("ticket_id", "N/A"),
        channel=x.get("channel", "email"),
        ticket_text=x.get("ticket_text", ""),
    ).model_dump()


app = (
    RunnableLambda(preprocess)
    | analysis
    | RunnableBranch(
        (is_out_of_scope, RunnableLambda(make_out_of_scope_ticket)),
        RunnablePassthrough.assign(response_draft=branch) | RunnableLambda(make_ticket),
    )
)

# Trace every run in Langfuse when credentials are present
tracer = CallbackHandler() if os.environ.get("LANGFUSE_SECRET_KEY") else None
if tracer:
    app = app.with_config(run_name="ticket-classifier-pipeline", callbacks=[tracer])


def stream_ticket(
    ticket: dict,
    config: dict | None = None,
) -> Iterator[tuple[dict | None, str]]:
    """Yield partial reply drafts as the selected model generates them."""
    run_config = dict(config or {})
    run_config.setdefault("run_name", "ticket-classifier-pipeline")
    if tracer:
        run_config.setdefault("callbacks", [tracer])

    analyzed = analysis.invoke(preprocess(ticket), config=run_config)
    if is_out_of_scope(analyzed):
        result = make_out_of_scope_ticket(analyzed)
        yield result, result["response_draft"]
        return

    response_draft = ""
    for chunk in streaming_branch.stream(analyzed, config=run_config):
        response_draft += chunk
        yield None, response_draft

    result = make_ticket({**analyzed, "response_draft": response_draft})
    yield result, response_draft


def show(ticket: dict) -> None:
    """Pretty-print a classified ticket as JSON."""
    print(json.dumps(ticket, indent=2))
