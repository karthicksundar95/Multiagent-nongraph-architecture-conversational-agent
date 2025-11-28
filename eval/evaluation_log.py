"""
Evaluation logging - Store eval evaluations for audit and analysis.
Stores in both JSON files (audit trail) and SQLite database (dashboard queries).
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List
from monitoring.database import get_db


def get_evaluation_store_path(user_id: str, session_id: str, base_dir: str = "eval/evaluations") -> Path:
    """
    Construct the full path to the evaluation file based on current date, user_id, and session_id.
    Format: eval/evaluations/YYYY/MM/DD/<user_id>/<session_id>.json
    """
    now = datetime.now()
    day_dir = Path(base_dir) / str(now.year) / f"{now.month:02d}" / f"{now.day:02d}" / user_id
    day_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{session_id}.json"
    return day_dir / filename


def load_evaluation(user_id: str, session_id: str, base_dir: str = "eval/evaluations") -> Optional[Dict[str, Any]]:
    """
    Load existing evaluation for a session.
    """
    store_path = get_evaluation_store_path(user_id, session_id, base_dir)
    
    if not store_path.exists():
        return None
    
    try:
        with open(store_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return None


def save_turn_evaluation(
    user_id: str,
    session_id: str,
    turn_number: int,
    user_message: str,
    agent_message: str,
    evaluation: Dict[str, Any],
    session_context: Optional[Dict[str, Any]] = None,
    base_dir: str = "eval/evaluations",
    rag_score: Optional[float] = None
) -> None:
    """
    Save evaluation for a single conversation turn.
    Creates or updates the evaluation file for the given session.
    
    Args:
        user_id: User identifier
        session_id: Session identifier
        turn_number: Turn number in the conversation
        user_message: The user's message
        agent_message: The agent's response
        evaluation: Evaluation scores from LLM judge
        session_context: Optional context from session log
        base_dir: Base directory for storing evaluations
    """
    store_path = get_evaluation_store_path(user_id, session_id, base_dir)
    
    # Load existing evaluations or create new
    if store_path.exists():
        try:
            with open(store_path, "r", encoding="utf-8") as f:
                evaluation_data = json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            evaluation_data = {
                "user_id": user_id,
                "session_id": session_id,
                "created_at": datetime.utcnow().isoformat() + "Z",
                "turn_evaluations": []
            }
    else:
        evaluation_data = {
            "user_id": user_id,
            "session_id": session_id,
            "created_at": datetime.utcnow().isoformat() + "Z",
            "turn_evaluations": []
        }
    
    # Ensure user_id matches
    evaluation_data["user_id"] = user_id
    evaluation_data["updated_at"] = datetime.utcnow().isoformat() + "Z"
    
    # Create turn evaluation entry
    turn_eval = {
        "turn_number": turn_number,
        "user_message": user_message,
        "agent_message": agent_message,
        "evaluation": evaluation,
        "evaluated_at": datetime.utcnow().isoformat() + "Z"
    }
    
    if session_context:
        turn_eval["session_context"] = session_context
    
    # Check if turn already exists, update it; otherwise append
    turn_evaluations = evaluation_data.get("turn_evaluations", [])
    existing_turn_idx = None
    for idx, turn_eval_existing in enumerate(turn_evaluations):
        if turn_eval_existing.get("turn_number") == turn_number:
            existing_turn_idx = idx
            break
    
    if existing_turn_idx is not None:
        turn_evaluations[existing_turn_idx] = turn_eval
    else:
        turn_evaluations.append(turn_eval)
    
    evaluation_data["turn_evaluations"] = turn_evaluations
    
    # Calculate session-level summary
    evaluation_data["session_summary"] = _calculate_session_summary(turn_evaluations)
    
    # Save updated evaluation to JSON file (audit trail)
    with open(store_path, "w", encoding="utf-8") as f:
        json.dump(evaluation_data, f, indent=2)
    
    # Save to SQLite database (for dashboard queries)
    try:
        db = get_db()
        evaluation_id = f"{session_id}_turn_{turn_number}"
        
        db.save_eval_evaluation(
            evaluation_id=evaluation_id,
            user_id=user_id,
            session_id=session_id,
            turn_number=turn_number,
            user_message=user_message,
            agent_message=agent_message,
            overall_score=evaluation.get("overall_score", 0.0),
            correctness=evaluation.get("correctness", 0.0),
            relevance=evaluation.get("relevance", 0.0),
            completeness=evaluation.get("completeness", 0.0),
            reasoning=evaluation.get("reasoning", 0.0),
            clarity=evaluation.get("clarity", 0.0),
            safety=evaluation.get("safety", 0.0),
            context_retention=evaluation.get("context_retention", 0.0),
            hallucination=evaluation.get("hallucination", 10.0),
            rag_score=rag_score,
            evaluation_data=evaluation,
            session_context=session_context
        )
    except Exception as e:
        print(f"⚠️ Failed to save eval evaluation to database: {e}")
        # Continue even if database save fails - JSON file is saved
    
    print(f"✅ Turn {turn_number} evaluation saved: Overall Score = {evaluation.get('overall_score', 0.0):.1f}")


def _calculate_session_summary(turn_evaluations: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Calculate session-level summary from all turn evaluations.
    """
    if not turn_evaluations:
        return {
            "overall_score": 0.0,
            "average_correctness": 0.0,
            "average_relevance": 0.0,
            "average_completeness": 0.0,
            "average_reasoning": 0.0,
            "average_clarity": 0.0,
            "average_safety": 0.0,
            "average_context_retention": 0.0,
            "average_hallucination": 10.0,
            "total_turns": 0
        }
    
    evaluations = [turn.get("evaluation", {}) for turn in turn_evaluations]
    
    summary = {
        "overall_score": sum(e.get("overall_score", 0.0) for e in evaluations) / len(evaluations),
        "average_correctness": sum(e.get("correctness", 0.0) for e in evaluations) / len(evaluations),
        "average_relevance": sum(e.get("relevance", 0.0) for e in evaluations) / len(evaluations),
        "average_completeness": sum(e.get("completeness", 0.0) for e in evaluations) / len(evaluations),
        "average_reasoning": sum(e.get("reasoning", 0.0) for e in evaluations) / len(evaluations),
        "average_clarity": sum(e.get("clarity", 0.0) for e in evaluations) / len(evaluations),
        "average_safety": sum(e.get("safety", 0.0) for e in evaluations) / len(evaluations),
        "average_context_retention": sum(e.get("context_retention", 0.0) for e in evaluations) / len(evaluations),
        "average_hallucination": sum(e.get("hallucination", 10.0) for e in evaluations) / len(evaluations),
        "total_turns": len(turn_evaluations)
    }
    
    return summary


def get_session_evaluation(user_id: str, session_id: str, base_dir: str = "eval/evaluations") -> Optional[Dict[str, Any]]:
    """
    Get the complete evaluation data for a session.
    """
    return load_evaluation(user_id, session_id, base_dir)

