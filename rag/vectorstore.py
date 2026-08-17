# rag/vectorstore.py
import sqlite3
import json
import os
import re
import numpy as np
import google.generativeai as genai
import logging

# Document class representing a retrieved text chunk
class Document:
    def __init__(self, page_content: str, metadata: dict = None):
        self.page_content = page_content
        self.metadata = metadata or {}

    def __repr__(self):
        return f"Document(page_content='{self.page_content[:30]}...', metadata={self.metadata})"

class SQLiteVectorStore:
    def __init__(self, db_path: str = "vector_store.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS embeddings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                namespace TEXT NOT NULL,
                content TEXT NOT NULL,
                metadata TEXT,
                embedding TEXT NOT NULL
            )
        """)
        conn.commit()
        conn.close()

    def _ensure_api_key(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key:
            genai.configure(api_key=api_key)
        else:
            # Fallback if config needs to be done elsewhere
            pass

    def _get_embedding(self, text: str, is_query: bool = False) -> list:
        self._ensure_api_key()
        task_type = "retrieval_query" if is_query else "retrieval_document"
        
        try:
            response = genai.embed_content(
                model="models/embedding-001",
                content=text,
                task_type=task_type
            )
            return response["embedding"]
        except Exception as e:
            logging.warning(f"Gemini Embedding API failed: {e}. Falling back to local hashing vectorizer.")
            return self._local_hashing_embedding(text)

    def _local_hashing_embedding(self, text: str, dimension: int = 768) -> list:
        vector = [0.0] * dimension
        words = re.findall(r'\w+', text.lower())
        for word in words:
            # Simple hash function to map word to index
            h = abs(hash(word)) % dimension
            vector[h] += 1.0
            
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = (np.array(vector) / norm).tolist()
        return vector

    def add_documents(self, documents: list, namespace: str):
        """
        documents: List of Document objects
        namespace: String identifier for the category of rules (e.g. sales_rules)
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for doc in documents:
            embedding = self._get_embedding(doc.page_content, is_query=False)
            embedding_json = json.dumps(embedding)
            metadata_json = json.dumps(doc.metadata)
            
            cursor.execute(
                "INSERT INTO embeddings (namespace, content, metadata, embedding) VALUES (?, ?, ?, ?)",
                (namespace, doc.page_content, metadata_json, embedding_json)
            )
            
        conn.commit()
        conn.close()

    def clear_namespace(self, namespace: str):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM embeddings WHERE namespace = ?", (namespace,))
        conn.commit()
        conn.close()

    def similarity_search(self, query: str, k: int = 4, namespace: str = None) -> list:
        """
        query: Search term
        k: Number of documents to return
        namespace: Filter by namespace
        """
        query_embedding = self._get_embedding(query, is_query=True)
        query_vector = np.array(query_embedding, dtype=np.float32)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if namespace:
            cursor.execute("SELECT content, metadata, embedding FROM embeddings WHERE namespace = ?", (namespace,))
        else:
            cursor.execute("SELECT content, metadata, embedding FROM embeddings")
            
        rows = cursor.fetchall()
        conn.close()
        
        if not rows:
            return []
            
        results = []
        for content, metadata_json, embedding_json in rows:
            doc_vector = np.array(json.loads(embedding_json), dtype=np.float32)
            
            # Compute cosine similarity
            dot = np.dot(query_vector, doc_vector)
            q_norm = np.linalg.norm(query_vector)
            d_norm = np.linalg.norm(doc_vector)
            
            if q_norm == 0 or d_norm == 0:
                sim = 0.0
            else:
                sim = float(dot / (q_norm * d_norm))
                
            metadata = json.loads(metadata_json) if metadata_json else {}
            metadata["score"] = sim
            results.append((sim, Document(page_content=content, metadata=metadata)))
            
        # Sort by similarity score descending
        results.sort(key=lambda x: x[0], reverse=True)
        
        # Return top k documents
        return [doc for _, doc in results[:k]]

# Global instance of the vector store
vector_store = SQLiteVectorStore()
