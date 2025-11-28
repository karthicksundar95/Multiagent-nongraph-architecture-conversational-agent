"""
Example usage of the LLM-as-a-Judge evaluation system.

This script demonstrates how to evaluate conversations:
1. Evaluate a complete session (reads from logs)
2. Evaluate a single turn directly
"""

import asyncio
from eval.evaluator import Evaluator


async def example_evaluate_session():
    """Example: Evaluate a complete session from logs."""
    evaluator = Evaluator()
    
    # Replace with an actual session_id from your conversation logs
    session_id = "your-session-id-here"
    
    try:
        result = evaluator.evaluate_session(session_id)
        print(f"\n✅ Evaluation complete for session {session_id}")
        print(f"Session Summary: {result.get('session_summary', {})}")
        print(f"Total Turns Evaluated: {len(result.get('turn_evaluations', []))}")
    except ValueError as e:
        print(f"❌ Error: {e}")


def example_evaluate_turn_direct():
    """Example: Evaluate a single turn directly."""
    evaluator = Evaluator()
    
    # Example turn data
    user_id = "user123"
    session_id = "session456"
    turn_number = 1
    user_message = "What is 2+2?"
    agent_message = "2+2 equals 4."
    
    session_context = {
        "original_query": "What is 2+2?",
        "original_goal_achieved": True,
        "confidence": 0.95,
        "plan_versions": []
    }
    
    evaluation = evaluator.evaluate_turn_direct(
        user_id=user_id,
        session_id=session_id,
        turn_number=turn_number,
        user_message=user_message,
        agent_message=agent_message,
        session_context=session_context
    )
    
    print(f"\n✅ Turn {turn_number} evaluated:")
    print(f"Overall Score: {evaluation.get('overall_score', 0.0):.1f}")
    print(f"Correctness: {evaluation.get('correctness', 0.0):.1f}")
    print(f"Relevance: {evaluation.get('relevance', 0.0):.1f}")
    print(f"Notes: {evaluation.get('notes', '')}")


if __name__ == "__main__":
    print("=== LLM-as-a-Judge Evaluation Examples ===\n")
    
    # Example 1: Evaluate a single turn directly
    print("Example 1: Evaluating a single turn directly")
    example_evaluate_turn_direct()
    
    # Example 2: Evaluate a complete session (uncomment and provide session_id)
    # print("\nExample 2: Evaluating a complete session from logs")
    # asyncio.run(example_evaluate_session())

