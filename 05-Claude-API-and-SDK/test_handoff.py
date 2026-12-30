"""Offline exercises. The SDK sends requests to an in-memory HTTP handler."""
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import anthropic
import httpx2

from handoff import evidence, generate, status_hint

GOOD = "Observed | 5xx fell to 1%.\nUnknown | Cause.\nCheck | Compare release logs."


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.requests = []
        self.output = io.StringIO()
        self.stop = "end_turn"
        self.text = GOOD
        self.status = 200
        self.error_code = None
        self.client = anthropic.Anthropic(
            api_key="offline-example",
            max_retries=0,
            base_url="https://example.invalid",
            http_client=httpx2.Client(transport=httpx2.MockTransport(self.handle)),
        )
        self.addCleanup(self.client.close)

    def handle(self, request):
        self.requests.append(json.loads(request.content))
        if request.url.path == "/v1/messages/count_tokens":
            return httpx2.Response(200, json={"input_tokens": 120})
        self.assertEqual(request.url.path, "/v1/messages")
        if self.status != 200:
            error = {"type": "rate_limit_error", "message": "Simulated limit"}
            if self.error_code:
                error["details"] = {"error_code": self.error_code}
            return httpx2.Response(self.status, json={"type": "error", "error": error},
                                   headers={"retry-after": "7"} if not self.error_code else {})
        return httpx2.Response(200, headers={"request-id": "req_lab"}, json={
            "type": "message", "id": "msg_lab", "role": "assistant", "model": "demo",
            "content": [{"type": "text", "text": self.text}],
            "stop_reason": self.stop, "stop_sequence": None,
            "usage": {"input_tokens": 120, "output_tokens": 24},
        })

    def run_app(self, **options):
        with redirect_stdout(self.output), redirect_stderr(io.StringIO()):
            generate(self.client, "demo", [{"type": "text", "text": "Lab data"}], **options)

    def test_count_only(self):
        self.run_app(count_only=True)
        self.assertEqual(len(self.requests), 1)
        self.assertNotIn("max_tokens", self.requests[0])

    def test_over_budget_blocks_generation(self):
        with self.assertRaisesRegex(ValueError, "Input limit"):
            self.run_app(limit=119)
        self.assertEqual(len(self.requests), 1)

    def test_follow_up_replays_history(self):
        self.run_app(follow_up=True)
        self.assertEqual(len(self.requests), 4)
        for count, create in zip(self.requests[::2], self.requests[1::2]):
            self.assertEqual(create, {**count, "max_tokens": 512})
        history = self.requests[-1]["messages"]
        self.assertEqual([m["role"] for m in history], ["user", "assistant", "user"])
        self.assertEqual(history[1]["content"][0]["text"], GOOD)
        self.assertIn("Draft 2", self.output.getvalue())

    def test_incomplete_or_refused_turn_blocks_follow_up(self):
        for self.stop in ("max_tokens", "refusal", "model_context_window_exceeded"):
            with self.subTest(reason=self.stop):
                self.requests.clear()
                with self.assertRaisesRegex(ValueError, self.stop):
                    self.run_app(follow_up=True)
                self.assertEqual(len(self.requests), 2)
                self.assertEqual(self.output.getvalue(), "")

    def test_bad_format_withheld(self):
        self.text = "All fixed."
        with self.assertRaisesRegex(ValueError, "three labeled lines"):
            self.run_app()
        self.assertEqual(self.output.getvalue(), "")

    def test_throttle_reports_wait(self):
        self.status = 429
        with self.assertRaises(anthropic.RateLimitError) as caught:
            self.run_app()
        self.assertIn("7 seconds", status_hint(caught.exception))
        self.assertEqual(len(self.requests), 2)

    def test_spend_cap_does_not_suggest_retry(self):
        self.status = 429
        self.error_code = "enforced_spend_limit_reached"
        with self.assertRaises(anthropic.RateLimitError) as caught:
            self.run_app()
        self.assertIn("Spend limit", status_hint(caught.exception))

    def test_reject_bad_attachment(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "example.txt"
            path.write_text("Fake file", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "PNG or PDF"):
                evidence(path, path)
        self.assertEqual(self.requests, [])


if __name__ == "__main__":
    unittest.main()
