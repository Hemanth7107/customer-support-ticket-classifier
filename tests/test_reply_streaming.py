import os
import unittest
from unittest.mock import Mock, patch

from langchain_core.messages import AIMessageChunk

with patch.dict(os.environ, {"LANGFUSE_SECRET_KEY": ""}):
    from ticket_classifier import replies
    from ticket_classifier import ui


class ReplyStreamingTests(unittest.TestCase):
    def test_reply_chain_yields_incremental_model_chunks(self) -> None:
        llm = Mock()
        llm.stream.return_value = iter(
            [
                AIMessageChunk(content="We will"),
                AIMessageChunk(content=" review this."),
            ]
        )

        with patch.object(replies, "get_llm", return_value=llm):
            chunks = list(
                replies.billing_reply_stream_chain.stream(
                    {"ticket_text": "I was charged twice."}
                )
            )

        self.assertEqual(chunks, ["We will", " review this."])
        llm.stream.assert_called_once()

    def test_ui_yields_streamed_outputs_without_post_stream_error(self) -> None:
        result = {
            "category": "Billing",
            "priority": "High",
            "routing_queue": "Billing Support",
            "response_draft": "We will review this.",
        }
        streamed_outputs = iter([(None, "We will"), (result, "We will review this.")])

        with patch.object(ui, "stream_ticket", return_value=streamed_outputs):
            outputs = list(
                ui.classify_ticket_ui(
                    "TCK-2001",
                    "email",
                    "I was charged twice.",
                )
            )

        self.assertEqual(
            outputs,
            [(None, "We will"), (result, "We will review this.")],
        )


if __name__ == "__main__":
    unittest.main()
