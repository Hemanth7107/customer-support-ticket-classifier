"""Configuration and environment settings."""

import os
from dotenv import load_dotenv

# Read .env and load values into environment variables
load_dotenv()

# Models, written as "provider:model_name"
MAIN_MODEL = "google_genai:gemini-3.5-flash-lite"
FALLBACK_MODEL = "google_genai:gemini-3.1-flash-lite"
MAX_RETRIES = 5

# Gemini API key (read by python-dotenv before this module is imported)
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

# Redis LLM prompt cache
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379")
CACHE_SECONDS = 24 * 60 * 60  # keep cached answers for 1 day
