# Customer Support Ticket Classifier

Automatically classifies incoming customer support tickets into **Category**, **Priority**, **Routing Queue**, and generates a **Response Draft** grounded strictly in the provided ticket text.

## How it works

```mermaid
flowchart LR
    A["Ticket Input"] --> B["Parallel Analysis + Guard"] --> C["Routed Response Draft"] --> D["Structured Ticket JSON"]
```

| Step | What happens | File |
|---|---|---|
| Analyse | classifies `category`, `priority`, `clarity`, and checks relevance, prompt injection, and escalation in one model call | `analysis.py`, `guard.py` |
| Write reply | selects the right response-draft chain (`billing`, `technical`, `general`, `vague`, or `held`) | `routing.py`, `replies.py` |
| Build ticket | produces the exact 4-field JSON output schema | `ticket.py` |

Uses **Gemini** (with automatic fallback model), **Redis** prompt caching, **Langfuse** prompt management & tracing, **FastAPI**, **Gradio**, and **Modal** deployment.

## Guardrails

- Prompt-injection tickets are held for manual review; urgent escalations are marked High priority.
- Unrelated questions (for example, general trivia) receive a fixed support-only redirect without a reply-generation call. Vague support requests remain eligible for clarification.
- Ticket input is validated before model processing: text is required and limited to 5,000 characters, ticket IDs to 100, and channels to 50.
- Generated output is validated against the exact category, priority, and routing-queue values; response drafts must be non-empty and no longer than 2,000 characters.
- Response prompts instruct the model to stay grounded in the ticket and not invent policies, timelines, or URLs. These safeguards reduce risk but do not replace human review.

## Expected Output Schema

```json
{
  "category": "Billing",
  "priority": "High",
  "routing_queue": "Billing Support",
  "response_draft": "We apologize for the inconvenience. We will review the duplicate charge and process a refund shortly. Please share your transaction ID if available."
}
```

## Project Structure

```
customer-support-ticket-classifier/
├── src/ticket_classifier/   core application, API, Gradio UI, and Modal app
├── scripts/                 upload prompts, upload dataset, and evaluate accuracy
├── data/                    golden test tickets (official + synthetic)
├── notebooks/               self-contained notebook version of the full project
├── docs/                    architecture, Langfuse testing, and Modal deployment guide
├── .env.example             environment variable template
├── pyproject.toml           dependencies and packaging
├── requirements.txt         pip-compatible dependencies
└── smoke.py                 Modal quick connectivity test
```

## Get Started

**1. Install** (Python 3.11+ and [uv](https://docs.astral.sh/uv/))

```bash
uv sync
```

**2. Configure environment variables**

Copy `.env.example` to `.env` and fill in your keys. Only `GEMINI_API_KEY` is required to run locally; Redis and Langfuse degrade gracefully when omitted.

```env
GEMINI_API_KEY=
LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
LANGFUSE_BASE_URL=
REDIS_URL=
```

**3. Upload initial prompts to Langfuse (once only)**

```bash
uv run python scripts/upload_prompts.py
```

**4. Launch the Gradio UI**

```bash
uv run python -m ticket_classifier.ui
```

Open `http://127.0.0.1:7860`, enter a ticket, and click **Submit**. The response draft streams as it is generated; the structured ticket appears when classification is complete.

**5. Run the FastAPI server**

```bash
uv run uvicorn ticket_classifier.api:api --reload
```

Open `http://localhost:8000/docs` to test `/health`, `/ticket`, and `/tickets`.

**6. Evaluate accuracy on golden data**

```bash
uv run python scripts/evaluate.py 10
```

## Other Guides

| Task | Guide |
|---|---|
| Understand the architecture and rules | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| Run Langfuse prompt experiments | [docs/TESTING.md](docs/TESTING.md) |
| Deploy FastAPI + Gradio on Modal | [docs/modal.txt](docs/modal.txt) |
| Run interactively in a notebook | `notebooks/ticket_classifier.ipynb` |

## Important Notes

- Do **not** run `scripts/upload_prompts.py` repeatedly—it pushes new `production` versions and overwrites edits made in Langfuse.
- Gemini Free Tier allows 15 requests/minute. For larger evaluation runs, uncomment the two `# [rate limit]` lines in `src/ticket_classifier/llm.py`.
- Never commit `.env`.
