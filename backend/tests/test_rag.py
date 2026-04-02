# backend/tests/test_rag.py

from app.rag.retriever import semantic_search


def test_semantic_search():
    docs = [
        "safe hotel near metro",
        "unsafe area at night",
        "friendly neighborhood"
    ]

    result = semantic_search("safe place", docs)

    assert isinstance(result, list)
    assert len(result) > 0