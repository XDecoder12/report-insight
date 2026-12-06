
import unittest

from unittest.mock import patch

from core.rag import (
    tokenize,
    build_chunks,
    index_documents,
    keyword_search,
    reciprocal_rank_fusion,
    hybrid_search,
    answer_query,
)

from core.schemas import DocumentData
from test_vector_store import FakeEmbeddingModel


class TestHybridSearch(unittest.TestCase):

    def setUp(self):

        self.model = FakeEmbeddingModel()

        self.document = DocumentData(
            document_name="Sample_DPR.pdf",
            document_type="DPR",
        )

        passages = [
            "Carriageway width is 7 metres.",
            "Design speed is 80 kmph.",
            "Retaining wall at chainage 24+500.",
            "Concrete item BOQ-102.",
        ]

        for page, text in enumerate(
            passages, start=1
        ):
            self.document.text_chunks.append({
                "text": text,
                "page_number": page,
                "source_type": "PDF_TEXT",
            })

        self.documents = [self.document]

        self.chunks = build_chunks(
            self.documents
        )

    def test_technical_tokenization(self):

        tokens = tokenize(
            "What is BOQ-102 at 24+500?"
        )

        self.assertIn("boq-102", tokens)
        self.assertIn("24+500", tokens)
        self.assertNotIn("what", tokens)

    def test_keyword_exact_match(self):

        results = keyword_search(
            "BOQ-102",
            self.chunks,
        )

        self.assertEqual(
            results[0]["page_number"], 4
        )

    def test_keyword_chainage(self):

        results = keyword_search(
            "24+500",
            self.chunks,
        )

        self.assertEqual(
            results[0]["page_number"], 3
        )

    def test_keyword_no_match(self):

        self.assertEqual(
            keyword_search(
                "unrelatedword",
                self.chunks,
            ),
            [],
        )

    def test_keyword_empty_query(self):

        self.assertEqual(
            keyword_search(
                "",
                self.chunks,
            ),
            [],
        )

    def test_rank_fusion(self):

        semantic = [
            {"chunk_id": "A", "score": 0.8},
            {"chunk_id": "B", "score": 0.7},
        ]

        keyword = [
            {"chunk_id": "B", "score": 5.0},
            {"chunk_id": "C", "score": 2.0},
        ]

        results = reciprocal_rank_fusion(
            semantic, keyword
        )

        self.assertEqual(
            results[0]["chunk_id"], "B"
        )

    def test_fusion_removes_duplicates(self):

        results = reciprocal_rank_fusion(
            [{"chunk_id": "A", "score": 0.8}],
            [{"chunk_id": "A", "score": 4.0}],
        )

        self.assertEqual(len(results), 1)

        self.assertEqual(
            results[0]["retrieval_method"],
            "hybrid",
        )

    def test_hybrid_search(self):

        store = index_documents(
            self.documents,
            model=self.model,
        )

        results = hybrid_search(
            "Road width",
            store,
            model=self.model,
        )

        self.assertEqual(
            results[0]["page_number"], 1
        )

    def test_answer_query(self):

        store = index_documents(
            self.documents,
            model=self.model,
        )

        result = answer_query(
            "Road width",
            self.documents,
            vector_store=store,
            model=self.model,
        )

        self.assertEqual(
            result["status"], "success"
        )

        self.assertTrue(result["sources"])

    def test_no_documents(self):

        result = answer_query(
            "Road width", []
        )

        self.assertEqual(
            result["status"],
            "no_documents",
        )

    def test_empty_question(self):

        result = answer_query(
            "", self.documents
        )

        self.assertEqual(
            result["status"],
            "invalid_query",
        )

    def test_insufficient_evidence(self):

        result = answer_query(
            "unrelatedword",
            self.documents,
            search_mode="keyword",
        )

        self.assertEqual(
            result["status"],
            "insufficient_evidence",
        )

    @patch("core.rag.build_vector_store")
    def test_keyword_fallback(self, mock_build):

        mock_build.side_effect = RuntimeError(
            "Model unavailable"
        )

        result = answer_query(
            "Carriageway width",
            self.documents,
        )

        self.assertEqual(
            result["search_mode"],
            "keyword_fallback",
        )

        self.assertTrue(result["sources"])
        self.assertTrue(result["warnings"])

    def test_source_preservation(self):

        result = answer_query(
            "BOQ-102",
            self.documents,
            search_mode="keyword",
        )

        source = result["sources"][0]

        self.assertEqual(
            source["document_name"],
            "Sample_DPR.pdf",
        )

        self.assertEqual(
            source["page_number"], 4
        )


if __name__ == "__main__":
    unittest.main()
