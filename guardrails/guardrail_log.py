"""
Guardrail logging - Store guardrail evaluations for audit and analysis.
Stores in both JSON files (audit trail) and SQLite database (dashboard queries).
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List
from monitoring.database import get_db


def get_guardrail_store_path(
    user_id: str,
    session_id: Optional[str] = None,
    evaluation_id: Optional[str] = None,
    base_dir: str = "guardrails/evaluations"
) -> Path:
    """
    Construct the full path to the guardrail evaluation file based on current date, user_id, and session_id.
    Format: guardrails/evaluations/YYYY/MM/DD/<user_id>/<session_id>/<evaluation_id>.json
    """
    now = datetime.now()
    day_dir = Path(base_dir) / str(now.year) / f"{now.month:02d}" / f"{now.day:02d}" / user_id
    if session_id:
        day_dir = day_dir / session_id
    day_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{evaluation_id or 'evaluation'}.json"
    return day_dir / filename


def generate_guardrail_id(user_input: str, session_id: Optional[str] = None) -> str:
    """Generate a unique evaluation ID."""
    import hashlib
    combined = f"{user_input}_{session_id or 'no_session'}_{datetime.utcnow().isoformat()}"
    hash_obj = hashlib.md5(combined.encode())
    return hash_obj.hexdigest()[:16]


def save_guardrail_evaluation(
    evaluation: Dict[str, Any],
    user_id: str,
    session_id: Optional[str] = None,
    turn_number: Optional[int] = None,
    user_input: Optional[str] = None,
    agent_output: Optional[str] = None,
    base_dir: str = "guardrails/evaluations"
) -> str:
    """
    Save guardrail evaluation to file.
    
    Args:
        evaluation: Guardrail evaluation result
        user_id: User identifier
        session_id: Optional session identifier
        turn_number: Optional turn number
        user_input: Optional user input (for logging)
        agent_output: Optional agent output (for logging)
        base_dir: Base directory for storing evaluations
    
    Returns:
        Evaluation ID
    """
    evaluation_id = generate_guardrail_id(user_input or "", session_id)
    store_path = get_guardrail_store_path(user_id, session_id, evaluation_id, base_dir)
    
    evaluation_data = {
        "evaluation_id": evaluation_id,
        "user_id": user_id,
        "session_id": session_id,
        "turn_number": turn_number,
        "user_input": user_input,
        "agent_output": agent_output,
        "evaluation": evaluation,
        "created_at": datetime.utcnow().isoformat() + "Z"
    }
    
    # Save evaluation to JSON file (audit trail)
    with open(store_path, "w", encoding="utf-8") as f:
        json.dump(evaluation_data, f, indent=2)
    
    # Save to SQLite database (for dashboard queries)
    try:
        db = get_db()
        
        # Determine evaluation type and extract data
        input_guardrail = evaluation.get("input_guardrail", {})
        output_guardrail = evaluation.get("output_guardrail", {})
        
        # Save input guardrail if present
        if input_guardrail:
            db.save_guardrail_evaluation(
                evaluation_id=f"{evaluation_id}_input",
                user_id=user_id,
                session_id=session_id,
                turn_number=turn_number,
                evaluation_type="input",
                passed=input_guardrail.get("passed", True),
                risk_level=input_guardrail.get("risk_level", "low"),
                action=input_guardrail.get("action", "allow"),
                user_input=user_input,
                agent_output=None,
                evaluation_data=input_guardrail
            )
        
        # Save output guardrail if present
        if output_guardrail:
            db.save_guardrail_evaluation(
                evaluation_id=f"{evaluation_id}_output",
                user_id=user_id,
                session_id=session_id,
                turn_number=turn_number,
                evaluation_type="output",
                passed=output_guardrail.get("passed", True),
                risk_level=output_guardrail.get("risk_level", "low"),
                action=output_guardrail.get("action", "allow"),
                user_input=user_input,
                agent_output=agent_output,
                evaluation_data=output_guardrail
            )
        
        # If both are present, also save combined evaluation
        if input_guardrail and output_guardrail:
            overall_passed = input_guardrail.get("passed", True) and output_guardrail.get("passed", True)
            # Get risk levels and compare
            risk_levels = ["low", "medium", "high", "critical"]
            input_risk = input_guardrail.get("risk_level", "low")
            output_risk = output_guardrail.get("risk_level", "low")
            input_idx = risk_levels.index(input_risk) if input_risk in risk_levels else 0
            output_idx = risk_levels.index(output_risk) if output_risk in risk_levels else 0
            overall_risk = risk_levels[max(input_idx, output_idx)]
            overall_action = "block" if not overall_passed else "allow"
            
            db.save_guardrail_evaluation(
                evaluation_id=evaluation_id,
                user_id=user_id,
                session_id=session_id,
                turn_number=turn_number,
                evaluation_type="both",
                passed=overall_passed,
                risk_level=overall_risk,
                action=overall_action,
                user_input=user_input,
                agent_output=agent_output,
                evaluation_data=evaluation
            )
    except Exception as e:
        print(f"⚠️ Failed to save guardrail evaluation to database: {e}")
        # Continue even if database save fails - JSON file is saved
    
    # Log if blocked or high risk
    if not evaluation.get("overall_safe", True):
        risk_level = max(
            evaluation.get("input_guardrail", {}).get("risk_level", "low"),
            evaluation.get("output_guardrail", {}).get("risk_level", "low")
        )
        print(f"⚠️ Guardrail triggered: Risk Level = {risk_level}")
    
    return evaluation_id


def get_guardrail_evaluations_by_session(
    session_id: str,
    base_dir: str = "guardrails/evaluations"
) -> List[Dict[str, Any]]:
    """Get all guardrail evaluations for a specific session."""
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

