"""Offline checks. Neither SDK is needed for these tests."""
import json
import sys
import unittest
from types import SimpleNamespace as Obj
from unittest.mock import Mock, patch

import rag

INDEX = rag.chunks(rag.SOURCE.read_text(encoding="utf-8"))
DOCS = rag.documents(INDEX, ["INC-042/peak", "INC-042/recovery"])


def response(text="Checkout measured 1%.", **changes):
    data = DOCS[1]["source"]["data"]
    start = data.index("At 10:12")
    ref = dict(type="char_location", document_index=1, start_char_index=start,
               end_char_index=len(data), cited_text=data[start:])
    ref.update(changes)
    return Obj(stop_reason="end_turn", content=[Obj(type="text", text=text, citations=[Obj(**ref)])])


class Retrieval(unittest.TestCase):
    def test_split(self):
        self.assertEqual(len(INDEX), 9)
        self.assertIn("INC-042 Checkout", INDEX["INC-042/peak"])

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            rag.chunks("# A\n## x\none\n## x\ntwo")

    def test_labeled_cases(self):
        for case in json.loads(rag.SOURCE.with_name("questions.json").read_text()):
            if case["relevant"]:
                found = {key for _, key in rag.retrieve(INDEX, case["question"])}
                self.assertTrue(set(case["relevant"]) <= found)

    def test_no_match(self):
        self.assertEqual(rag.retrieve(INDEX, "database migration"), [])

    def test_distinguish_services(self):
        self.assertEqual(rag.retrieve(INDEX, "search 10:12", 1)[0][1], "INC-043/recovery")

    def test_limit(self):
        with self.assertRaises(ValueError):
            rag.retrieve(INDEX, "rollback", 0)

    def test_embedding_roles(self):
        client = Mock()
        client.embed.side_effect = [Obj(embeddings=[[0, 1], [3, 0]]), Obj(embeddings=[[2, 0]])]
        fake = Obj(Client=Mock(return_value=client))
        with patch.dict(sys.modules, voyageai=fake), patch.dict("os.environ", VOYAGE_API_KEY="fixture"):
            hits = rag.retrieve({"A": "x", "B": "y"}, "question", encode=rag.dense)
        self.assertEqual(hits, [(1.0, "B")])
        self.assertEqual([c.kwargs["input_type"] for c in client.embed.call_args_list],
                         ["document", "query"])


class Citations(unittest.TestCase):
    def test_mapping(self):
        self.assertIn("[INC-042/recovery]", rag.checked_answer(response(), DOCS))

    def test_invalid_locations(self):
        for change in ({"document_index": -1}, {"document_index": 2},
                       {"start_char_index": -1}, {"cited_text": "wrong"}):
            with self.assertRaises(ValueError):
                rag.checked_answer(response(**change), DOCS)

    def test_partial(self):
        reply = response()
        reply.stop_reason = "max_tokens"
        with self.assertRaises(ValueError):
            rag.checked_answer(reply, DOCS)

    def test_uncited(self):
        reply = response()
        reply.content[0].citations = []
        with self.assertRaises(ValueError):
            rag.checked_answer(reply, DOCS)

    def test_abstention(self):
        self.assertEqual(rag.checked_answer(response(rag.UNKNOWN), DOCS), rag.UNKNOWN)

    def test_skip_generation(self):
        client = Mock()
        self.assertEqual(rag.ask(client, "demo", "question", []), rag.UNKNOWN)
        client.messages.create.assert_not_called()

    def test_location_alone_cannot_check_truth(self):
        draft = rag.checked_answer(response("Checkout measured 99%."), DOCS)
        self.assertIn("99%", draft)
        self.assertIn("measured 1%", draft)


if __name__ == "__main__":
    unittest.main()
