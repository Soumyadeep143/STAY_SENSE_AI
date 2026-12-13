"""Regression coverage for the shipped semantic_search API."""
from app.rag.retriever import semantic_search


def test_search_never_returns_documents_from_a_previous_corpus():
    first = ["budget hotel by the Bangkok river", "small train station in rural Thailand"]
    second = ["Japanese temple gardens in Kyoto"]
    first_hits = semantic_search("hotel by the river", first, top_k=9)
    second_hits = semantic_search("temple", second, top_k=9)
    assert len(first_hits) == 2
    assert {item["document"] for item in first_hits} == set(first)
    assert [item["document"] for item in second_hits] == second
    assert all(item["distance_l2_squared"] >= 0 for item in first_hits + second_hits)


def test_empty_corpus_and_empty_query_return_no_hits():
    assert semantic_search("hotel", []) == []
    assert semantic_search(" ", ["sample document"]) == []


def test_legacy_empty_index_is_safe_and_never_yields_negative_ids(monkeypatch, tmp_path):
    from app.rag import vector_store

    output = tmp_path / 'empty.faiss'
    output.touch()
    monkeypatch.setattr(vector_store, '_index', None)
    monkeypatch.setattr(vector_store.settings, 'FAISS_INDEX_PATH', str(output))
    query = [0.0] * vector_store.DIMENSION
    assert vector_store.search(query, k=100).tolist() == []
    vector_store.add_embeddings([query])
    assert vector_store.search(query, k=100).tolist() == [0]
    assert output.stat().st_size == 0


def test_catalog_retriever_uses_a_real_sample_corpus_and_enforces_filters():
    from app.rag.retriever import RAGRetriever

    retriever = RAGRetriever()
    assert retriever.index.ntotal == 248
    hits = retriever.search('Riverside Retreat, Bangkok', filters={'city':'Bangkok', 'price_range':(20,30)})
    assert [h['hotel_name'] for h in hits] == ['Riverside Retreat']
    assert all(h['data_kind']=='sample' and not h['bookable'] for h in hits)


def test_offline_builder_preserves_existing_artifact_on_failure_and_verifies_output(tmp_path):
    import faiss
    import numpy as np
    import pytest
    from scripts.ingest_data import build_index_file

    vectors, result = tmp_path / 'embeddings.npy', tmp_path / 'nested/index.bin'
    result.parent.mkdir()
    result.write_bytes(b'old artifact')
    vectors.touch()
    with pytest.raises(ValueError, match='No generated embeddings'):
        build_index_file(vectors, result)
    assert result.read_bytes() == b'old artifact'
    np.save(vectors, np.ones((3, 384), dtype=np.float32), allow_pickle=False)
    assert build_index_file(vectors, result) == 3
    index = faiss.read_index(str(result))
    assert (index.ntotal, index.d) == (3, 384)
    assert list(result.parent.iterdir()) == [result]
