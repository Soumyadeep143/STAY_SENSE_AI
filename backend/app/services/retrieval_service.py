# backend/app/services/retrieval_service.py

from app.rag.retriever import semantic_search

def retrieve_context(query: str, tool_data: dict):
    """
    Combines structured + unstructured data and performs semantic retrieval.
    """

    documents = []

    # flatten tool data
    for source, data in tool_data.items():
        if isinstance(data, list):
            for item in data:
                documents.append(str(item))
        elif isinstance(data, dict):
            documents.append(str(data))

    # semantic search (FAISS)
    context = semantic_search(query, documents)

    return context