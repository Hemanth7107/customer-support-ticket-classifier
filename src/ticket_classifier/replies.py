"""Response draft generation chains per ticket type."""

from collections.abc import Iterator

from langchain_core.messages import BaseMessageChunk
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompt_values import PromptValue
from langchain_core.runnables import RunnableGenerator, RunnableLambda

from ticket_classifier.llm import get_llm
from ticket_classifier.prompts import get_prompt


def stream_model(prompts: Iterator[PromptValue]) -> Iterator[BaseMessageChunk]:
    for prompt in prompts:
        yield from get_llm().stream(prompt)


def make_chains(name: str):
    prompt = get_prompt(name)
    reply_chain = (
        prompt
        | RunnableLambda(lambda prompt_value: get_llm().invoke(prompt_value))
        | StrOutputParser()
    )
    streaming_reply_chain = (
        prompt
        | RunnableGenerator(stream_model)
        | StrOutputParser()
    )
    return reply_chain, streaming_reply_chain


billing_reply_chain, billing_reply_stream_chain = make_chains("billing_reply")
technical_reply_chain, technical_reply_stream_chain = make_chains("technical_reply")
general_reply_chain, general_reply_stream_chain = make_chains("general_reply")
vague_reply_chain, vague_reply_stream_chain = make_chains("vague_reply")

# Prompt injection tickets never invoke an LLM reply generator; return a safe fixed acknowledgement
held_reply = RunnableLambda(
    lambda x: (
        "Thank you for contacting support. Your ticket has been received and routed "
        "to our support team for manual review."
    )
)
