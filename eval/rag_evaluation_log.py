import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List


def get_rag_evaluation_store_path(
    evaluation_id: str,
    base_dir: str = "eval/rag_evaluations"
) -> Path:
    """
    Construct the full path to the RAG evaluation file based on current date.
    Format: eval/rag_evaluations/YYYY/MM/DD/<evaluation_id>.json
    """
    now = datetime.now()
    day_dir = Path(base_dir) / str(now.year) / f"{now.month:02d}" / f"{now.day:02d}"
    day_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{evaluation_id}.json"
    return day_dir / filename


def generate_evaluation_id(query: str, session_id: Optional[str] = None) -> str:
    """
    Generate a unique evaluation ID from query and optional session_id.
    """
    import hashlib
    combined = f"{query}_{session_id or 'no_session'}"
    hash_obj = hashlib.md5(combined.encode())
    return hash_obj.hexdigest()[:16]


def save_rag_evaluation(
    query: str,
    retrieved_documents: List[str],
    evaluation: Dict[str, Any],
    session_id: Optional[str] = None,
    user_id: Optional[str] = None,
    turn_number: Optional[int] = None,
    base_dir: str = "eval/rag_evaluations"
) -> str:
    """
    Save RAG evaluation to file.
    
    Args:
        query: The search query
        retrieved_documents: List of retrieved document chunks
        evaluation: Evaluation results from RAGEvaluator
        session_id: Optional session identifier
        user_id: Optional user identifier
        turn_number: Optional turn number
        base_dir: Base directory for storing evaluations
    
    Returns:
        Evaluation ID
    """
    evaluation_id = generate_evaluation_id(query, session_id)
    store_path = get_rag_evaluation_store_path(evaluation_id, base_dir)
    
    evaluation_data = {
        "evaluation_id": evaluation_id,
        "query": query,
        "session_id": session_id,
        "user_id": user_id,
        "turn_number": turn_number,
        "retrieved_documents": retrieved_documents,
        "evaluation": evaluation,
        "created_at": datetime.utcnow().isoformat() + "Z"
    }
    
    # Save evaluation
    with open(store_path, "w", encoding="utf-8") as f:
        json.dump(evaluation_data, f, indent=2)
    
    print(f"✅ RAG evaluation saved: {store_path}")
    print(f"   Query: {query[:50]}...")
    print(f"   Precision@K: {evaluation.get('precision_at_k', 'N/A')}")
    print(f"   Contradiction: {evaluation.get('contradiction_detected', False)}")
    print(f"   Coverage Score: {evaluation.get('query_coverage', {}).get('coverage_score', 'N/A')}")
    
    return evaluation_id


def load_rag_evaluation(evaluation_id: str, base_dir: str = "eval/rag_evaluations") -> Optional[Dict[str, Any]]:
    """
    Load a RAG evaluation by ID.
    """
    # Search in date-based directories
    base_path = Path(base_dir)
    for log_file in base_path.rglob(f"{evaluation_id}.json"):
        try:
            with open(log_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            continue
    return None


def get_rag_evaluations_by_session(
    session_id: str,
    base_dir: str = "eval/rag_evaluations"
) -> List[Dict[str, Any]]:
    """
    Get all RAG evaluations for a specific session.
    """
    evaluations = []
    base_path = Path(base_dir)
    
    for log_file in base_path.rglob("*.json"):
        try:
            with open(log_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if data.get("session_id") == session_id:
                    evaluations.append(data)
        except (json.JSONDecodeError, FileNotFoundError):
            continue
    
    return sorted(evaluations, key=lambda x: x.get("created_at", ""), reverse=True)


def get_rag_evaluations_by_query(
    query: str,
    base_dir: str = "eval/rag_evaluations"
) -> List[Dict[str, Any]]:
    """
    Get all RAG evaluations for a specific query (or similar queries).
    """
    evaluations = []
    base_path = Path(base_dir)
    query_lower = query.lower()
    
    for log_file in base_path.rglob("*.json"):
        try:
            with open(log_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                stored_query = data.get("query", "").lower()
                if query_lower in stored_query or stored_query in query_lower:
                    evaluations.append(data)
        except (json.JSONDecodeError, FileNotFoundError):
            continue
    
    return sorted(evaluations, key=lambda x: x.get("created_at", ""), reverse=True)

