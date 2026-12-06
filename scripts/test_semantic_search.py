
from core.schemas import DocumentData

from core.rag import (
    index_documents,
    semantic_search,
)


def main():
    document = DocumentData(
        document_name="Sample_DPR.pdf",
        document_type="DPR",
    )

    sample_passages = [
        "The proposed carriageway width is 7 metres.",
        "The design speed of the highway is 80 kmph.",
        "The total project length is 24.5 kilometres.",
        "The pavement consists of bituminous layers.",
        "The estimated quantity of concrete is 500 cubic metres.",
    ]

    for page_number, text in enumerate(
        sample_passages,
        start=1,
    ):
        document.text_chunks.append({
            "chunk_id": f"SAMPLE-{page_number}",
            "text": text,
            "page_number": page_number,
            "source_type": "PDF_TEXT",
        })

    print("\nBuilding semantic vector index...")

    store = index_documents([document])

    print("Indexed chunks:", store.size)
    print("Vector dimensions:", store.dimension)

    queries = [
        "How wide is the road?",
        "What is the maximum design velocity?",
        "How long is the proposed highway?",
        "Which material is used for pavement?",
    ]

    for query in queries:
        print("\n" + "=" * 60)
        print("Query:", query)

        results = semantic_search(
            query=query,
            vector_store=store,
            top_k=2,
        )

        if not results:
            print("Insufficient matching evidence.")
            continue

        for rank, result in enumerate(
            results,
            start=1,
        ):
            print(f"\nResult {rank}")
            print("Similarity:", result["score"])
            print("Document:", result["document_name"])
            print("Page:", result["page_number"])
            print("Evidence:", result["text"])


if __name__ == "__main__":
    main()
