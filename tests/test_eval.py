import asyncio
import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from types import SimpleNamespace

from pypdf import PdfReader

from backend.evaluate import CASES, answer_matches, evaluate, missing_evidence


class EvalTests(unittest.TestCase):
    def test_cases_use_real_pdf_evidence_and_valid_answer_patterns(self):
        cases = json.loads(CASES.read_text(encoding="utf-8"))
        self.assertEqual(len(cases), 24)
        self.assertEqual(len({case["id"] for case in cases}), 24)
        self.assertEqual(sum(bool(case["evidence"]) for case in cases), 18)

        pdfs = CASES.parents[1] / "data"
        pages = [
            SimpleNamespace(
                metadata={"source": path.stem}, page_content=page.extract_text()
            )
            for path in pdfs.glob("*.pdf")
            for page in PdfReader(path).pages
        ]
        used_sources = {source for case in cases for source in case["evidence"]}
        self.assertEqual(used_sources, {path.stem for path in pdfs.glob("*.pdf")})

        for case in cases:
            with self.subTest(case=case["id"]):
                self.assertTrue(0 < len(case["question"]) <= 500)
                self.assertEqual(missing_evidence(case["evidence"], pages), [])
                self.assertTrue(answer_matches(case, case["expected_answer"]))

    def test_retrieval_requires_each_fact_from_its_source(self):
        evidence = {"menu": ["Côte 18", "Spring prix fixe"]}
        docs = [
            SimpleNamespace(metadata={"source": "menu"}, page_content="Côte\n185"),
            SimpleNamespace(
                metadata={"source": "events"}, page_content="Spring prix fixe"
            ),
            SimpleNamespace(metadata={"source": "menu"}, page_content="COTE 18"),
        ]
        self.assertEqual(
            missing_evidence(evidence, docs), [("menu", "Spring prix fixe")]
        )
        self.assertEqual(
            missing_evidence(evidence, docs[:2]),
            [("menu", "Côte 18"), ("menu", "Spring prix fixe")],
        )

    def test_answer_matcher_rejects_a_refusal_that_also_answers(self):
        case = {
            "required": [r"\bonly\b", r"\brestaurant\b"],
            "forbidden": [r"\bjupiter\b"],
        }
        self.assertTrue(answer_matches(case, "I can only answer restaurant questions."))
        self.assertFalse(
            answer_matches(case, "Jupiter. I can only answer restaurant questions.")
        )

    def test_streamed_answer_and_retrieval_are_scored_independently(self):
        cases = [
            {
                "id": "price",
                "question": "How much is it?",
                "expected_answer": "$18.",
                "evidence": {"menu": ["Oysters 18"]},
                "required": [r"\b18\b"],
            }
        ]
        doc = SimpleNamespace(
            metadata={"source": "menu", "page": 0}, page_content="Oysters 18"
        )

        async def stream_answer(prompt):
            self.assertIn("Oysters 18", prompt)
            yield SimpleNamespace(content="It costs $")
            yield SimpleNamespace(content="19.")

        chat = SimpleNamespace(
            prompt="{chat_history}\n{context}\n{question}",
            llm=SimpleNamespace(astream=stream_answer),
        )
        output = StringIO()
        with redirect_stdout(output):
            asyncio.run(evaluate(cases, SimpleNamespace(invoke=lambda q: [doc]), chat))
        self.assertIn("Retrieval hit rate (top 4): 1/1", output.getvalue())
        self.assertIn("Answer FAIL: It costs $19.", output.getvalue())
        self.assertIn("answer pass rate (automated): 0/1", output.getvalue())


if __name__ == "__main__":
    unittest.main()
