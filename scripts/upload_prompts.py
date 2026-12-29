"""Upload initial prompts to Langfuse ONCE.

WARNING: Running this again creates new versions in Langfuse and promotes them to
'production', overwriting edits you made in the Langfuse UI.

Usage:
    uv run python scripts/upload_prompts.py
"""

from ticket_classifier.prompts import upload_prompts

if __name__ == "__main__":
    upload_prompts()
