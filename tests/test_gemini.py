import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.state_machine import CallContext
from backend.main import InitiateCallRequest, initiate_call
from voice.pipeline import run_voice_turn
from voice.gemini import GeminiError


class GeminiIntegrationTests(unittest.TestCase):
    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "gemini-test"})
    @patch("voice.gemini.urlopen")
    def test_objection_uses_gemini_without_sending_customer_data(self, mock_urlopen):
        response = unittest.mock.MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(
            {"candidates": [{"content": {"parts": [{"text": "I understand your concern."}]}}]}
        ).encode("utf-8")
        mock_urlopen.return_value = response
        context = CallContext(customer_name="Private Customer", due_amount_inr=9876)

        run_voice_turn(context, "hello")
        run_voice_turn(context, "1998")
        turn = run_voice_turn(context, "I already paid")

        self.assertTrue(turn.used_llm)
        self.assertEqual(turn.reply_text, "I understand your concern.")
        request = mock_urlopen.call_args.args[0]
        request_body = request.data.decode("utf-8")
        self.assertNotIn("Private Customer", request_body)
        self.assertNotIn("9876", request_body)
        self.assertNotIn("I already paid", request_body)
        self.assertEqual(request.get_header("X-goog-api-key"), "test-key")

    @patch.dict(os.environ, {}, clear=True)
    @patch("voice.gemini.urlopen")
    def test_missing_key_keeps_local_objection_response(self, mock_urlopen):
        context = CallContext(customer_name="Customer", due_amount_inr=100)
        run_voice_turn(context, "hello")
        run_voice_turn(context, "1998")

        turn = run_voice_turn(context, "I already paid")

        self.assertFalse(turn.used_llm)
        self.assertTrue(turn.reply_text)
        mock_urlopen.assert_not_called()

    @patch("voice.pipeline.generate_objection_reply", side_effect=GeminiError("Unavailable"))
    def test_failed_gemini_turn_can_be_retried(self, _mock_generate):
        context = CallContext(customer_name="Customer", due_amount_inr=100)
        run_voice_turn(context, "hello")
        run_voice_turn(context, "1998")
        previous_turns = context.turns

        with self.assertRaises(GeminiError):
            run_voice_turn(context, "I already paid")

        self.assertEqual(context.state.value, "INFORM_DUE_AMOUNT")
        self.assertEqual(context.turns, previous_turns)

    @patch("backend.main.DRY_RUN", False)
    def test_live_call_is_blocked_without_provider_integration(self):
        payload = InitiateCallRequest(
            customer_id="TEST-1",
            customer_name="Test Customer",
            phone_e164="+919876543210",
            language="en",
            due_amount_inr=100,
        )

        with self.assertRaises(HTTPException) as raised:
            initiate_call(payload)

        self.assertEqual(raised.exception.status_code, 503)


if __name__ == "__main__":
    unittest.main()
