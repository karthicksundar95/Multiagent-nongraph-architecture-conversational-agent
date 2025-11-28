"""
Main evaluator module that orchestrates LLM-as-a-Judge evaluation.
Reads from conversation logs and session logs, evaluates, and stores results.
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional
from eval.llm_judge import LLMJudge
from eval.evaluation_log import save_turn_evaluation, get_session_evaluation


class Evaluator:
    """
    Main evaluator that coordinates evaluation of conversations.
    """
    
    def __init__(self, api_key: str | None = None, model: str = "gpt-4o-mini"):
        self.judge = LLMJudge(api_key=api_key, model=model)
    
    def evaluate_session(
        self,
        session_id: str,
        conversation_logs_dir: str = "memory/conversation_logs",
        session_logs_dir: str = "memory/session_logs"
    ) -> Dict[str, Any]:
        """
        Evaluate all turns in a session by reading conversation and session logs.
        
        Args:
            session_id: The session ID to evaluate
            conversation_logs_dir: Directory containing conversation logs
            session_logs_dir: Directory containing session logs
        
        Returns:
            Dictionary with evaluation results
        """
        # Load conversation log
        conversation_data = self._load_conversation_log(session_id, conversation_logs_dir)
        if not conversation_data:
            raise ValueError(f"Conversation log not found for session {session_id}")
        
        # Load session log for context
        session_data = self._load_session_log(session_id, session_logs_dir)
        
        user_id = conversation_data.get("user_id", "unknown")
        messages = conversation_data.get("messages", [])
        
        # Group messages by turn
        turns = self._group_messages_by_turn(messages)
        
        # Evaluate each turn
        for turn_number, turn_messages in turns.items():
            user_msg = turn_messages.get("user")
            agent_msg = turn_messages.get("assistant")
            
            if not user_msg or not agent_msg:
                print(f"⚠️ Skipping turn {turn_number}: Missing user or agent message")
                continue
            
            # Extract session context if available
            session_context = None
            if session_data:
                session_context = {
                    "original_query": session_data.get("original_query", ""),
                    "original_goal_achieved": session_data.get("state_snapshot", {}).get("original_goal_achieved", False),
                    "confidence": session_data.get("state_snapshot", {}).get("confidence", 0.0),
                    "plan_versions": session_data.get("plan_versions", [])
                }
            
            # Evaluate turn
            evaluation = self.judge.evaluate_turn(
                user_message=user_msg.get("content", ""),
                agent_message=agent_msg.get("content", ""),
                session_context=session_context
            )
            
            # Save evaluation
            save_turn_evaluation(
                user_id=user_id,
                session_id=session_id,
                turn_number=turn_number,
                user_message=user_msg.get("content", ""),
                agent_message=agent_msg.get("content", ""),
                evaluation=evaluation,
                session_context=session_context
            )
        
        # Return final evaluation data
        return get_session_evaluation(user_id, session_id) or {}
    
    def evaluate_turn_direct(
        self,
        user_id: str,
        session_id: str,
        turn_number: int,
        user_message: str,
        agent_message: str,
        session_context: Optional[Dict[str, Any]] = None,
        rag_score: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Evaluate a single turn directly (useful for real-time evaluation).
        
        Args:
            user_id: User identifier
            session_id: Session identifier
            turn_number: Turn number
            user_message: User's message
            agent_message: Agent's response
            session_context: Optional session context
            rag_score: Optional overall RAG score (0-10) combining memory and document RAG
        
        Returns:
            Evaluation dictionary
        """
        # Evaluate
        evaluation = self.judge.evaluate_turn(
            user_message=user_message,
            agent_message=agent_message,
            session_context=session_context,
            rag_score=rag_score
        )
        
        # Save
        save_turn_evaluation(
            user_id=user_id,
            session_id=session_id,
            turn_number=turn_number,
            user_message=user_message,
            agent_message=agent_message,
            evaluation=evaluation,
            session_context=session_context
        )
        
        return evaluation
    
    def _load_conversation_log(self, session_id: str, base_dir: str) -> Optional[Dict[str, Any]]:
        """Load conversation log for a session."""
        # Search in date-based directories
        base_path = Path(base_dir)
        for log_file in base_path.rglob(f"{session_id}.json"):
            try:
                with open(log_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                continue
        return None
    
    def _load_session_log(self, session_id: str, base_dir: str) -> Optional[Dict[str, Any]]:
        """Load session log for a session."""
        # Search in date-based directories
        base_path = Path(base_dir)
        for log_file in base_path.rglob(f"{session_id}.json"):
            try:
                with open(log_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                continue
        return None
    
    def _group_messages_by_turn(self, messages: list) -> Dict[int, Dict[str, Any]]:
        """Group messages by turn number."""
        turns = {}
        for msg in messages:
            turn_num = msg.get("turn_number", 1)
            role = msg.get("role", "")
            
            if turn_num not in turns:
                turns[turn_num] = {}
            
            if role == "user":
                turns[turn_num]["user"] = msg
            elif role == "assistant":
                turns[turn_num]["assistant"] = msg
        
        return turns

