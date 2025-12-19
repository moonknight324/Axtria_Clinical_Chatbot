"""
Vector store for document retrieval using FAISS.
"""
import numpy as np
from sentence_transformers import SentenceTransformer
from typing import List, Tuple
import faiss


class VectorStore:
    def __init__(self, model_name: str = 'all-MiniLM-L6-v2'):
        self.model = SentenceTransformer(model_name)
        self.index = None
        self.chunks: List[str] = []
        
    def build_index(self, chunks: List[str]):
        """Build FAISS index from text chunks."""
        self.chunks = chunks
        embeddings = self.model.encode(chunks, convert_to_numpy=True)
        
        # Normalize for cosine similarity
        faiss.normalize_L2(embeddings)
        
        # Create FAISS index
        dimension = embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dimension)  # Inner product for cosine sim
        self.index.add(embeddings.astype('float32'))
        
    def search(self, query: str, top_k: int = 5) -> List[Tuple[str, float]]:
        """Search for relevant chunks with improved retrieval."""
        if self.index is None or len(self.chunks) == 0:
            return []
        
        query_embedding = self.model.encode([query], convert_to_numpy=True)
        faiss.normalize_L2(query_embedding)
        
        # Search for more candidates initially
        search_k = min(top_k * 2, len(self.chunks))
        scores, indices = self.index.search(query_embedding.astype('float32'), search_k)
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            # Lower threshold to 0.2 for better recall
            if idx < len(self.chunks) and score > 0.2:
                results.append((self.chunks[idx], float(score)))
        
        # Return top_k results
        return results[:top_k]
