# Customer Support Ticket Classifier — Architecture

For quickstart instructions, see [README.md](../README.md).

## 1. System Overview

```mermaid
flowchart LR
    subgraph interfaces["Interfaces"]
        UI["Gradio UI<br/>ui.py"]
        API["FastAPI REST API<br/>api.py"]
        EVAL["Evaluation Script<br/>scripts/evaluate.py"]
        MODAL["Modal Cloud<br/>modal_app.py"]
    end

    PIPE["Ticket Pipeline<br/>pipeline.py"]

    subgraph services["External Services"]
        GEM["Gemini (Main + Fallback)<br/>llm.py"]
        REDIS[("Redis<br/>Prompt Cache")]
        LF["Langfuse<br/>Prompts, Traces, Datasets"]
    end

    UI --> PIPE
    API --> PIPE
    EVAL --> PIPE
    MODAL --> UI
    MODAL --> API
    PIPE --> REDIS
    PIPE --> GEM
    PIPE <--> LF
```

| Service | Purpose | If Unavailable |
|---|---|---|
| Gemini | Classifies tickets and drafts responses (automatically retries with fallback model) | Application cannot run |
| Redis | Caches LLM prompt responses (24h TTL) to avoid duplicate API calls | App runs normally without cache |
| Langfuse | Manages versioned prompts (`production` label), traces runs, stores datasets | Falls back to local prompts in `prompts.py`; tracing skipped |

## 2. Ticket Processing Flow

```mermaid
flowchart TD
    IN["Ticket Input<br/>(ticket_id, channel, ticket_text)"] --> PRE["preprocess<br/>strip whitespace"]

    subgraph parallel["Parallel Analysis (analysis.py)"]
        CAT["category<br/>Billing | Technical | General"]
        PRI["priority<br/>High | Medium | Low"]
        CLR["clarity<br/>clear | vague"]
        GRD["guard (structured)<br/>prompt_injection, urgent_escalation"]
    end

    PRE --> CAT
    PRE --> PRI
    PRE --> CLR
    PRE --> GRD

    CAT --> ROUTE{"Conditional Routing<br/>(routing.py)"}
    PRI --> ROUTE
    CLR --> ROUTE
    GRD --> ROUTE

    ROUTE -->|prompt_injection| R0["held_reply (fixed safe text)"]
    ROUTE -->|vague| R1["vague_reply_chain"]
    ROUTE -->|Billing| R2["billing_reply_chain"]
    ROUTE -->|Technical| R3["technical_reply_chain"]
    ROUTE -->|General / default| R4["general_reply_chain"]

    R0 --> TICKET["make_ticket<br/>(ticket.py)"]
    R1 --> TICKET
    R2 --> TICKET
    R3 --> TICKET
    R4 --> TICKET
    TICKET --> OUT["Exact 4-Field JSON Schema"]
```

## 3. Routing & Ticket Rules

### Response Draft Routing (`routing.py`)

First matching rule wins:

| Order | Condition | Selected Chain |
|---|---|---|
| 1 | `guard.prompt_injection == True` | `held_reply` (no LLM call; prevents reply hijacking) |
| 2 | `clarity == "vague"` | `vague_reply_chain` (politely asks for details) |
| 3 | `category == "billing"` | `billing_reply_chain` |
| 4 | `category == "technical"` | `technical_reply_chain` |
| 5 | Otherwise | `general_reply_chain` |

### Category, Priority, and Queue Mapping (`ticket.py`)

- **Vague tickets** (without urgent escalation) always map to:
  - `category = "General"`, `priority = "Low"`, `routing_queue = "General Support"`
- **Clear tickets** map deterministically:
  - `Billing` -> `Billing Support`
  - `Technical` -> `Technical Support`
  - `General` -> `General Support`
- **Urgent escalation guard** (`guard.urgent_escalation == True`) guarantees `priority = "High"`.
- **Final Output Schema** (strictly preserved across pipeline, API, and UI):
  ```json
  {
    "category": "Billing | Technical | General",
    "priority": "High | Medium | Low",
    "routing_queue": "Billing Support | Technical Support | General Support",
    "response_draft": "string"
  }
  ```

## 4. Module Map (`src/ticket_classifier/`)

| File | Responsibility |
|---|---|
| `config.py` | Loads `.env` and stores model names, retry count, and Redis settings |
| `cache.py` | Enables LangChain `RedisCache` with JSON check and graceful fallback |
| `llm.py` | Initializes main + fallback Gemini models and optional rate limiter |
| `prompts.py` | Fetches prompts from Langfuse (`ticketclassifier-*`) with local backups |
| `guard.py` | Pydantic `TicketGuard` structured check for prompt injection & urgent escalation |
| `analysis.py` | Runs `category`, `priority`, `clarity`, and `guard` in `RunnableParallel` |
| `replies.py` | Defines grounded reply chains and `held_reply` |
| `routing.py` | Label cleaner (`clean`) and `RunnableBranch` routing logic |
| `ticket.py` | Deterministic mapping to the 4-field ticket JSON schema |
| `pipeline.py` | Connects all Runnables and attaches Langfuse `CallbackHandler` |
| `api.py` | FastAPI `/health`, `/ticket`, and priority-sorted batch `/tickets` endpoints |
| `ui.py` | Gradio web interface |
| `modal_app.py` | Modal deployment for CLI runner, authenticated FastAPI, and Gradio UI |
