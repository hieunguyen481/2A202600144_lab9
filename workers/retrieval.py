"""
workers/retrieval.py — Retrieval Worker
Sprint 2: Implement retrieval từ ChromaDB, trả về chunks + sources.

Input (từ AgentState):
    - task: câu hỏi cần retrieve
    - top_k: số chunks cần lấy (mặc định 3)

Output (vào AgentState):
    - retrieved_chunks: list of {"text", "source", "score", "metadata"}
    - retrieved_sources: list of source filenames

Gọi độc lập để test:
    python workers/retrieval.py
"""

import os
import sys
import io
from pathlib import Path
from typing import List, Dict, Any, Optional, Callable
from dotenv import load_dotenv

# Fix Unicode encoding for Windows console
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

load_dotenv()

# ─────────────────────────────────────────────
# Worker Contract (xem contracts/worker_contracts.yaml)
# Input:  {"task": str, "top_k": int = 3}
# Output: {"retrieved_chunks": list, "retrieved_sources": list, "error": dict | None}
# ─────────────────────────────────────────────

WORKER_NAME = "retrieval_worker"
DEFAULT_TOP_K = 3
CHROMA_DB_DIR = Path(__file__).parent.parent / "chroma_db"


def _get_embedding_fn() -> Optional[Callable[[str], List[float]]]:
    """
    Trả về embedding function.
    Ưu tiên: OpenAI > Sentence Transformers (offline)
    """
    # Option A: OpenAI (preferred - faster, no download needed)
    try:
        from openai import OpenAI
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not set")
        
        client = OpenAI(api_key=api_key)
        
        def embed_openai(text: str) -> List[float]:
            if not text.strip():
                return [0.0] * 1536
            response = client.embeddings.create(
                input=text,
                model="text-embedding-3-small"
            )
            return response.data[0].embedding
        
        print(f"[{WORKER_NAME}] Using OpenAI text-embedding-3-small")
        return embed_openai
    except Exception as e:
        print(f"[{WORKER_NAME}] OpenAI embedding failed: {e}, trying Sentence Transformers...")
        pass

    # Option B: Sentence Transformers (offline, không cần API key)
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("all-MiniLM-L6-v2")
        
        def embed_local(text: str) -> List[float]:
            return model.encode([text])[0].tolist() if text.strip() else [0.0] * 384
        
        print(f"[{WORKER_NAME}] Using Sentence Transformers (offline)")
        return embed_local
    except ImportError:
        print(f"[{WORKER_NAME}] Sentence Transformers not available")
        pass

    return None


def retrieve_from_chroma(
    query: str,
    top_k: int = DEFAULT_TOP_K,
    db_path: Path = CHROMA_DB_DIR
) -> Dict[str, Any]:
    """
    Retrieve chunks từ ChromaDB dựa trên query embedding.

    Args:
        query: Câu hỏi/tìm kiếm từ user
        top_k: Số chunks cần lấy (default 3)
        db_path: Đường dẫn đến ChromaDB

    Returns:
        Dict:
        {
            "retrieved_chunks": [
                {"text": str, "source": str, "score": float, "metadata": dict},
                ...
            ],
            "retrieved_sources": ["doc1.txt", "doc2.txt"],
            "error": None hoặc {"message": str, "type": str}
        }
    """
    try:
        import chromadb
        
        # Get embedding function
        embed_fn = _get_embedding_fn()
        if not embed_fn:
            return {
                "retrieved_chunks": [],
                "retrieved_sources": [],
                "error": {
                    "message": "No embedding function available",
                    "type": "embedding_error"
                }
            }
        
        # Load ChromaDB
        if not db_path.exists():
            return {
                "retrieved_chunks": [],
                "retrieved_sources": [],
                "error": {
                    "message": f"ChromaDB not found at {db_path}",
                    "type": "db_not_found"
                }
            }
        
        client = chromadb.PersistentClient(path=str(db_path))
        
        try:
            collection = client.get_collection("rag_lab")
        except Exception as e:
            return {
                "retrieved_chunks": [],
                "retrieved_sources": [],
                "error": {
                    "message": f"Collection 'rag_lab' not found: {e}",
                    "type": "collection_error"
                }
            }
        
        # Embed query
        query_embedding = embed_fn(query)
        
        # Query ChromaDB
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"]
        )
        
        # Parse results
        chunks = []
        sources_set = set()
        
        if results and results.get("documents") and len(results["documents"]) > 0:
            for doc, meta, distance in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0]
            ):
                # Convert distance to similarity score (1 - distance for cosine)
                score = 1.0 - distance
                
                chunk = {
                    "text": doc,
                    "source": meta.get("source", "unknown"),
                    "score": score,
                    "metadata": meta
                }
                chunks.append(chunk)
                sources_set.add(Path(meta.get("source", "unknown")).name)
        
        return {
            "retrieved_chunks": chunks,
            "retrieved_sources": list(sources_set),
            "error": None
        }
    
    except Exception as e:
        import traceback
        return {
            "retrieved_chunks": [],
            "retrieved_sources": [],
            "error": {
                "message": f"Retrieval failed: {str(e)}",
                "type": "retrieval_error",
                "traceback": traceback.format_exc()
            }
        }


def run(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Worker entry point - nhận state từ supervisor, trả về state cập nhật.
    
    Input from state:
        - task: str (câu hỏi)
        - (optional) top_k: int
    
    Output to state:
        - retrieved_chunks: list
        - retrieved_sources: list
        - workers_called: append "retrieval_worker"
    """
    task = state.get("task", "")
    top_k = state.get("top_k", DEFAULT_TOP_K)
    
    # Call retrieval
    result = retrieve_from_chroma(task, top_k=top_k, db_path=CHROMA_DB_DIR)
    
    # Update state
    state["retrieved_chunks"] = result["retrieved_chunks"]
    state["retrieved_sources"] = result["retrieved_sources"]
    
    if result["error"]:
        state["history"].append(f"[{WORKER_NAME}] ERROR: {result['error']['message']}")
    else:
        state["history"].append(
            f"[{WORKER_NAME}] retrieved {len(result['retrieved_chunks'])} chunks "
            f"from {len(result['retrieved_sources'])} sources"
        )
    
    state["workers_called"].append(WORKER_NAME)
    return state


# ─────────────────────────────────────────────
# CLI / Test
# ─────────────────────────────────────────────

if __name__ == "__main__":
    print("="*80)
    print(f"  {WORKER_NAME.upper()} - STANDALONE TEST")
    print("="*80)
    
    # Test cases
    test_queries = [
        "SLA xử lý ticket P1 là bao lâu?",
        "Khách hàng yêu cầu hoàn tiền vì sản phẩm lỗi, quy trình như thế nào?",
        "Cấp quyền Level 3 để khắc phục sự cố khẩn cấp cần gì?",
    ]
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n[TEST {i}] Query: {query}")
        print("-" * 80)
        
        result = retrieve_from_chroma(query, top_k=3)
        
        if result["error"]:
            print(f"❌ Error: {result['error']['message']}")
            if "traceback" in result["error"]:
                print(result["error"]["traceback"])
        else:
            print(f"✅ Retrieved {len(result['retrieved_chunks'])} chunks from {len(result['retrieved_sources'])} sources")
            for j, chunk in enumerate(result["retrieved_chunks"], 1):
                print(f"\n  [Chunk {j}] Score: {chunk['score']:.3f}")
                print(f"  Source: {chunk['source']}")
                print(f"  Section: {chunk['metadata'].get('section', 'N/A')}")
                print(f"  Text: {chunk['text'][:150]}...")
    
    print("\n" + "="*80)
    print("  Test complete!")
    print("="*80)
# Test độc lập
# ─────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("Retrieval Worker — Standalone Test")
    print("=" * 50)

    test_queries = [
        "SLA ticket P1 là bao lâu?",
        "Điều kiện được hoàn tiền là gì?",
        "Ai phê duyệt cấp quyền Level 3?",
    ]

    for query in test_queries:
        print(f"\n▶ Query: {query}")
        result = run({"task": query})
        chunks = result.get("retrieved_chunks", [])
        print(f"  Retrieved: {len(chunks)} chunks")
        for c in chunks[:2]:
            print(f"    [{c['score']:.3f}] {c['source']}: {c['text'][:80]}...")
        print(f"  Sources: {result.get('retrieved_sources', [])}")

    print("\n✅ retrieval_worker test done.")
