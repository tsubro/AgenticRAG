import chromadb
from chromadb.config import Settings
import uuid6

class VectorStore:
    def __init__(self, path: str = "./chroma_db"):
        self.client = chromadb.PersistentClient(path=path)
        self.collection = self.client.get_or_create_collection(name="knowledge_base")

    def add_documents(self, documents: list[dict]):
        """
        Adds documents to the collection.
        documents: list of dicts with keys 'text', 'metadata', and optionally 'id'.
        """
        if not documents:
            return

        ids = [doc.get("id", str(uuid6.uuid7())) for doc in documents]
        documents_text = [doc["text"] for doc in documents]
        metadatas = [doc.get("metadata", {}) for doc in documents]

        self.collection.upsert(
            ids=ids,
            documents=documents_text,
            metadatas=metadatas
        )

    def search(self, query: str, n_results: int = 5) -> list[dict]:
        """
        Searches for documents similar to the query.
        """
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results
        )
        
        # Flatten results
        formatted_results = []
        if results["documents"]:
            for i, doc_text in enumerate(results["documents"][0]):
                formatted_results.append({
                    "text": doc_text,
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {}
                })
        
        return formatted_results
