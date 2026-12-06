import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.rag.vector_store import index_knowledge_base


if __name__ == "__main__":
    print("Indexing synthetic incidents and runbooks with local Ollama embeddings...")
    result = index_knowledge_base()
    print("\nKNOWLEDGE BASE INDEXED")
    print("---------------------")
    print(f"Source documents: {result['source_documents']}")
    print(f"Chunks indexed: {result['chunks_indexed']}")
    print(f"Total chunks in Chroma collection: {result['collection_count']}")
