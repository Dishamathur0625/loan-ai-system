# rag/retriever.py
from rag.vectorstore import vector_store

class RAGRetriever:
    def __init__(self, namespace: str):
        self.namespace = namespace

    def retrieve(self, query: str, k: int = 4):
        return vector_store.similarity_search(
            query=query,
            k=k,
            namespace=self.namespace
        )
