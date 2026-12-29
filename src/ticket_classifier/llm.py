"""Gemini chat model initialization with automatic fallback and optional rate limiting."""

from typing import Any

from langchain.chat_models import init_chat_model

# Ensure Redis cache is initialized before any model calls
import ticket_classifier.cache  # noqa: F401
from ticket_classifier.config import (
    FALLBACK_MODEL,
    GEMINI_API_KEY,
    MAIN_MODEL,
    MAX_RETRIES,
)

# RATE LIMITER for Gemini (off by default).
# Turn it on during batch evaluation to stay below Free Tier 15 calls/min:
# uncomment the 2 lines marked [rate limit] below, then comment them back out afterwards.
gemini_options: dict = {"max_retries": MAX_RETRIES}
# from langchain_core.rate_limiters import InMemoryRateLimiter  # [rate limit]
# gemini_options["rate_limiter"] = InMemoryRateLimiter(requests_per_second=14 / 60, max_bucket_size=1)  # [rate limit]

_main_model: Any | None = None
_fallback_model: Any | None = None


def require_gemini_models() -> tuple[Any, Any]:
    """Initialize Gemini models on first use and provide a clear configuration error."""
    global _main_model, _fallback_model

    if not GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY is not configured. "
            "Add it to a .env file or set it in the environment."
        )

    if _main_model is None or _fallback_model is None:
        options = {**gemini_options, "api_key": GEMINI_API_KEY}
        _main_model = init_chat_model(MAIN_MODEL, **options)
        _fallback_model = init_chat_model(FALLBACK_MODEL, **options)

    return _main_model, _fallback_model


def get_llm() -> Any:
    main_model, fallback_model = require_gemini_models()
    return main_model.with_fallbacks([fallback_model])
