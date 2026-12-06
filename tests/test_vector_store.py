
import unittest

import numpy as np

from core.rag import (
    RAGChunk,
    generate_embeddings,
    build_vector_store,
    semantic_search,
    index_documents,
)

from core.schemas import DocumentData


class FakeEmbeddingModel:
    """Deterministic model for offline testing."""

    def encode(self, texts, **kwargs):
        vectors = []

        for text in texts:
            text = text.lower()

            if any(
                word in text
                for word in [
                    "width",
                    "wide",
                    "carriageway",
                ]
            ):
                vector = [1.0, 0.0, 0.0]

            elif "speed" in text:
                vector = [0.0, 1.0, 0.0]

            else:
                vector = [0.0, 0.0, 1.0]

            vectors.append(vector)

        return np.array(
            vectors,
            dtype=np.float32,
        )


class TestVectorStore(unittest.TestCase):

    def setUp(self):
        self.model = FakeEmbeddingModel()

        self.chunks = [
            RAGChunk(
                chunk_id="CHUNK-001",
                document_id="DOC-001",
                document_name="DPR.pdf",
                document_type="DPR",
                text="Carriageway width is 7 metres.",
                page_number=10,
            ),
            RAGChunk(
                chunk_id="CHUNK-002",
                document_id="DOC-001",
                document_name="DPR.pdf",
                document_type="DPR",
                text="Design speed is 80 kmph.",
                page_number=15,
            ),
            RAGChunk(
                chunk_id="CHUNK-003",
                document_id="DOC-002",
                document_name="BOQ.xlsx",
                document_type="BOQ",
                text="Concrete quantity is 500 cubic metres.",
                sheet_name="Estimate",
                row_number=25,
            ),
        ]

    def test_embedding_shape(self):
        embeddings = generate_embeddings(
            ["Road width", "Design speed"],
            model=self.model,
        )

        self.assertEqual(
            embeddings.shape,
            (2, 3),
        )

    def test_embedding_dtype(self):
        embeddings = generate_embeddings(
            ["Road width"],
            model=self.model,
        )

        self.assertEqual(
            embeddings.dtype,
            np.float32,
        )

    def test_normalized_embeddings(self):
        embeddings = generate_embeddings(
            ["Road width", "Design speed"],
            model=self.model,
        )

        norms = np.linalg.norm(
            embeddings,
            axis=1,
        )

        np.testing.assert_allclose(
            norms,
            [1.0, 1.0],
        )

    def test_empty_embeddings(self):
        embeddings = generate_embeddings(
            [],
            model=self.model,
        )

        self.assertEqual(
            embeddings.shape,
            (0, 0),
        )

    def test_invalid_text(self):
        with self.assertRaises(ValueError):
            generate_embeddings(
                [""],
                model=self.model,
            )

    def test_vector_store_size(self):
        store = build_vector_store(
            self.chunks,
            model=self.model,
        )

        self.assertEqual(store.size, 3)
        self.assertEqual(store.index.ntotal, 3)

    def test_vector_dimension(self):
        store = build_vector_store(
            self.chunks,
            model=self.model,
        )

        self.assertEqual(
            store.dimension,
            3,
        )

    def test_semantic_relevance(self):
        store = build_vector_store(
            self.chunks,
            model=self.model,
        )

        results = semantic_search(
            "How wide is the road?",
            store,
            model=self.model,
        )

        self.assertEqual(
            results[0]["chunk_id"],
            "CHUNK-001",
        )

    def test_source_metadata(self):
        store = build_vector_store(
            self.chunks,
            model=self.model,
        )

        results = semantic_search(
            "Road width",
            store,
            model=self.model,
        )

        self.assertEqual(
            results[0]["page_number"],
            10,
        )

        self.assertEqual(
            results[0]["document_name"],
            "DPR.pdf",
        )

    def test_empty_query(self):
        store = build_vector_store(
            self.chunks,
            model=self.model,
        )

        self.assertEqual(
            semantic_search(
                "",
                store,
                model=self.model,
            ),
            [],
        )

    def test_empty_vector_store(self):
        store = build_vector_store(
            [],
            model=self.model,
        )

        self.assertEqual(store.size, 0)

        self.assertEqual(
            semantic_search(
                "Highway",
                store,
                model=self.model,
            ),
            [],
        )

    def test_top_k_limit(self):
        store = build_vector_store(
            self.chunks,
            model=self.model,
        )

        results = semantic_search(
            "Road width",
            store,
            top_k=1,
            model=self.model,
        )

        self.assertEqual(len(results), 1)

    def test_minimum_score_filter(self):
        store = build_vector_store(
            self.chunks,
            model=self.model,
        )

        results = semantic_search(
            "Road width",
            store,
            top_k=3,
            model=self.model,
            min_score=0.9,
        )

        self.assertEqual(len(results), 1)

    def test_document_indexing_pipeline(self):
        document = DocumentData(
            document_name="Highway_DPR.pdf",
            document_type="DPR",
        )

        document.text_chunks.append({
            "text": "Design speed is 100 kmph.",
            "page_number": 20,
            "source_type": "PDF_TEXT",
        })

        store = index_documents(
            [document],
            model=self.model,
        )

        self.assertEqual(store.size, 1)

        results = semantic_search(
            "Design speed",
            store,
            model=self.model,
        )

        self.assertEqual(
            results[0]["page_number"],
            20,
        )


if __name__ == "__main__":
    unittest.main()
