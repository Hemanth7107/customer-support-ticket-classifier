import unittest

from pydantic import ValidationError

from ticket_classifier.schemas import (
    TicketAnalysis,
    TicketGuard,
    TicketRequest,
    TicketResponse,
)


class TicketRequestTests(unittest.TestCase):
    def test_rejects_blank_ticket_text(self) -> None:
        with self.assertRaises(ValidationError):
            TicketRequest(ticket_text="   ")

    def test_rejects_ticket_text_over_limit(self) -> None:
        with self.assertRaises(ValidationError):
            TicketRequest(ticket_text="x" * 5001)

    def test_rejects_ticket_id_over_limit(self) -> None:
        with self.assertRaises(ValidationError):
            TicketRequest(ticket_id="x" * 101, ticket_text="Help")

    def test_rejects_non_string_ticket_text(self) -> None:
        with self.assertRaises(ValidationError):
            TicketRequest(ticket_text=None)


class TicketResponseTests(unittest.TestCase):
    def test_rejects_unknown_classification_values(self) -> None:
        with self.assertRaises(ValidationError):
            TicketResponse(
                category="Unknown",
                priority="Low",
                routing_queue="General Support",
                response_draft="We can help.",
            )

    def test_rejects_blank_or_overlong_response(self) -> None:
        for response in ("   ", "x" * 2001):
            with self.subTest(response_length=len(response)):
                with self.assertRaises(ValidationError):
                    TicketResponse(
                        category="General",
                        priority="Low",
                        routing_queue="General Support",
                        response_draft=response,
                    )


class TicketGuardTests(unittest.TestCase):
    def test_out_of_scope_messages_skip_classification(self) -> None:
        guard = TicketGuard(
            prompt_injection=False,
            urgent_escalation=False,
            out_of_scope=True,
        )
        self.assertTrue(guard.should_skip_classification)

    def test_injection_does_not_use_out_of_scope_redirect(self) -> None:
        guard = TicketGuard(
            prompt_injection=True,
            urgent_escalation=False,
            out_of_scope=True,
        )
        self.assertFalse(guard.should_skip_classification)

    def test_analysis_contains_classification_and_guard_results(self) -> None:
        result = TicketAnalysis(
            category="General",
            priority="Low",
            clarity="vague",
            guard=TicketGuard(
                prompt_injection=False,
                urgent_escalation=False,
                out_of_scope=True,
            ),
        )
        self.assertTrue(result.guard.should_skip_classification)


if __name__ == "__main__":
    unittest.main()
