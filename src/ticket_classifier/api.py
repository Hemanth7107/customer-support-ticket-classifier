"""FastAPI REST API for Customer Support Ticket Classifier.

Start locally with:
    uv run uvicorn ticket_classifier.api:api --reload
Then open http://localhost:8000/docs
"""

from fastapi import FastAPI, HTTPException

from ticket_classifier.pipeline import app as ticket_chain
from ticket_classifier.schemas import TicketRequest, TicketResponse

api = FastAPI(
    title="Customer Support Ticket Classifier",
    description="Classifies customer support tickets into category, priority, routing queue, and a grounded response draft.",
    version="0.1.0",
)


@api.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@api.post("/ticket", response_model=TicketResponse)
def classify_ticket(item: TicketRequest) -> dict:
    try:
        return ticket_chain.invoke(
            item.model_dump(),
            config={"metadata": {"langfuse_tags": ["single", item.channel]}},
        )
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@api.post("/tickets", response_model=list[TicketResponse])
def classify_many_tickets(items: list[TicketRequest]) -> list[dict]:
    try:
        inputs = [item.model_dump() for item in items]
        tickets = ticket_chain.batch(
            inputs,
            # Limit concurrency to stay safely within Gemini rate limits
            config={"max_concurrency": 2, "metadata": {"langfuse_tags": ["batch"]}},
        )
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    order = {"High": 0, "Medium": 1, "Low": 2}
    return sorted(tickets, key=lambda ticket: order[ticket["priority"]])
