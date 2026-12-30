"""No account, API key, network connection or third-party packages required."""

import io
import unittest
from contextlib import redirect_stderr
from unittest.mock import Mock, patch

import batch_review as batch
import incident_tool as app


def calls():
    return app.demo(messages=[{}])


def final():
    return app.demo(messages=[{}, {}, {}])


class ToolTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(redirect_stderr(io.StringIO()))

    def test_signed_change(self):
        self.assertEqual(app.change_pp({"start": 1, "end": 8}), 7)
        self.assertEqual(app.change_pp({"start": 8, "end": 1}), -7)
        self.assertEqual(app.change_pp({"start": 0, "end": 100}), 100)

    def test_invalid_input_becomes_error_result(self):
        call = calls()["content"][0]
        for args in (None, {}, {"start": 1, "end": 8, "extra": 0},
                     {"start": True, "end": 8}, {"start": "1", "end": 8},
                     {"start": -1, "end": 8}, {"start": 1, "end": 101},
                     {"start": 1, "end": 9}):
            with self.subTest(args=args):
                checked = {}
                result = app.dispatch({**call, "input": args}, checked)
                self.assertTrue(result["is_error"])
                self.assertEqual(result["tool_use_id"], "rise")
                self.assertEqual(checked, {})

    def test_unknown_tool(self):
        call = {**calls()["content"][0], "name": "deploy"}
        self.assertTrue(app.dispatch(call, {})["is_error"])

    def test_parallel_ids_and_history(self):
        first = calls()
        first["content"].insert(0, {"type": "text", "text": "Checking both intervals."})
        send = Mock(side_effect=[first, final()])
        self.assertEqual(app.run(send, "demo")["after_rollback_pp"], -7)
        history = send.call_args.kwargs["messages"]
        self.assertEqual([m["role"] for m in history], ["user", "assistant", "user"])
        self.assertEqual(history[1]["content"], first["content"])
        self.assertEqual([r["tool_use_id"] for r in history[2]["content"]], ["rise", "fall"])

    def test_recover_one_bad_call(self):
        first = calls()
        first["content"][1]["input"]["end"] = 101
        retry = {"stop_reason": "tool_use", "content": [
            {**calls()["content"][1], "id": "corrected"}]}
        send = Mock(side_effect=[first, retry, final()])
        app.run(send, "demo")
        results = send.call_args_list[1].kwargs["messages"][-1]["content"]
        self.assertNotIn("is_error", results[0])
        self.assertTrue(results[1]["is_error"])
        self.assertEqual(send.call_count, 3)

    def test_duplicate_id_rejected_before_execution(self):
        first = calls()
        first["content"][1]["id"] = "rise"
        with patch.object(app, "dispatch") as execute:
            with self.assertRaisesRegex(ValueError, "tool ID"):
                app.run(Mock(return_value=first), "demo")
            execute.assert_not_called()

    def test_stop_reasons_prevent_execution(self):
        for stop in ("max_tokens", "pause_turn", "refusal", "schema_enforcement_failed"):
            with self.subTest(stop=stop), patch.object(app, "dispatch") as execute:
                with self.assertRaisesRegex(ValueError, stop):
                    app.run(Mock(return_value={**calls(), "stop_reason": stop}), "demo")
                execute.assert_not_called()

    def test_no_answer_without_evidence(self):
        with self.assertRaisesRegex(ValueError, "Both intervals"):
            app.run(Mock(return_value=final()), "demo")

    def test_unreliable_report(self):
        for text in ('{', '{"to_peak_pp":7,"after_rollback_pp":7,"cause_confirmed":false}',
                     '{"to_peak_pp":7,"after_rollback_pp":-7,"cause_confirmed":true}',
                     '{"to_peak_pp":7,"after_rollback_pp":-7,"cause_confirmed":0}'):
            with self.subTest(text=text):
                bad = final()
                bad["content"][0]["text"] = text
                with self.assertRaises(ValueError):
                    app.run(Mock(side_effect=[calls(), bad]), "demo")

    def test_request_limit(self):
        repeat = [{"stop_reason": "tool_use", "content": [
            {**calls()["content"][0], "id": str(i)}]} for i in range(3)]
        send = Mock(side_effect=repeat)
        with self.assertRaisesRegex(ValueError, "limit"):
            app.run(send, "demo")
        self.assertEqual(send.call_count, 3)

    def test_tool_limit(self):
        group = [{"type": "tool_use", "id": str(i)} for i in range(5)]
        with patch.object(app, "dispatch") as execute:
            with self.assertRaisesRegex(ValueError, "limit"):
                app.run(Mock(return_value={"stop_reason": "tool_use", "content": group}), "demo")
            execute.assert_not_called()

    def test_optional_parameters(self):
        send = Mock(side_effect=app.demo)
        app.run(send, "demo", cache=True, effort="medium")
        req = send.call_args.kwargs
        self.assertEqual(req["system"][0]["cache_control"]["type"], "ephemeral")
        self.assertEqual(req["thinking"]["type"], "adaptive")
        self.assertEqual(req["output_config"]["effort"], "medium")
        self.assertEqual(req["output_config"]["format"]["schema"], app.REPORT)


class BatchTests(unittest.TestCase):
    def test_out_of_order(self):
        rows = batch.sample_rows()
        expected = {"inc042-1005": "expired", "inc042-1012": "verified 1%"}
        self.assertEqual(batch.reconcile(rows), expected)
        self.assertEqual(batch.reconcile(reversed(rows)), expected)

    def test_missing_and_duplicate(self):
        row = batch.sample_rows()[0]
        self.assertEqual(batch.reconcile([row])["inc042-1005"], "missing")
        with self.assertRaises(ValueError):
            batch.reconcile([row, row])

    def test_truncated_or_wrong_success(self):
        row = batch.sample_rows()[0]
        message = row["result"]["message"]
        for stop, text in (("max_tokens", "1%"), ("end_turn", "8%")):
            message.update(stop_reason=stop, content=[{"type": "text", "text": text}])
            self.assertEqual(batch.reconcile([row])["inc042-1012"], "review")

    def test_partial_failures(self):
        for status in ("canceled", "errored", "expired"):
            row = {"custom_id": "inc042-1005", "result": {"type": status}}
            self.assertEqual(batch.reconcile([row])["inc042-1005"], status)


if __name__ == "__main__":
    unittest.main()
