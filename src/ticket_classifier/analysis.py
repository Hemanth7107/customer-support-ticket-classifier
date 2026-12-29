"""Structured ticket analysis in one model call."""

from langchain_core.runnables import RunnableLambda
from langchain_core.runnables import RunnableParallel, RunnablePassthrough

from ticket_classifier.llm import require_gemini_models
from ticket_classifier.prompts import get_prompt
from ticket_classifier.schemas import TicketAnalysis


def run_analysis(prompt_value):
    main_model, fallback_model = require_gemini_models()
    main_analysis = main_model.with_structured_output(TicketAnalysis)
    fallback_analysis = fallback_model.with_structured_output(TicketAnalysis)
    return main_analysis.with_fallbacks([fallback_analysis]).invoke(prompt_value)


analysis_chain = get_prompt("analysis") | RunnableLambda(run_analysis)

# Preserve ticket fields alongside the structured result for routing and tracing.
analysis = RunnableParallel(
    result=analysis_chain,
    ticket_id=RunnablePassthrough().pick("ticket_id"),
    channel=RunnablePassthrough().pick("channel"),
    ticket_text=RunnablePassthrough().pick("ticket_text"),
) | RunnableLambda(
    lambda x: {
        "category": x["result"].category,
        "priority": x["result"].priority,
        "clarity": x["result"].clarity,
        "guard": x["result"].guard,
        "ticket_id": x["ticket_id"],
        "channel": x["channel"],
        "ticket_text": x["ticket_text"],
    }
)
