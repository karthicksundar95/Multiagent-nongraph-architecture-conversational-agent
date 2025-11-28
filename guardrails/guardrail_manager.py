"""
Guardrail Manager - Main interface for guardrail system.
Orchestrates input and output guardrails.
"""

from typing import Dict, Any, Optional, List
from guardrails.guardrail_agent import GuardrailAgent
from guardrails.guardrail_log import save_guardrail_evaluation


class GuardrailManager:
    """
    Main guardrail manager that coordinates input and output evaluations.
    """
    
    def __init__(self, api_key: str | None = None, model: str = "gpt-4o-mini"):
        self.agent = GuardrailAgent(api_key=api_key, model=model)
    
    def check_input(
        self,
        user_input: str,
        user_id: str,
        conversation_context: Optional[List[Dict[str, Any]]] = None,
        session_id: Optional[str] = None,
        turn_number: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Check user input for safety and policy compliance.
        
        Args:
            user_input: The user's input message
            user_id: User identifier
            conversation_context: Optional conversation history
            session_id: Optional session identifier
            turn_number: Optional turn number
        
        Returns:
            Guardrail evaluation result with action recommendation
        """
        evaluation = self.agent.evaluate_input(user_input, conversation_context)
        
        # Log evaluation
        save_guardrail_evaluation(
            evaluation={"input_guardrail": evaluation, "output_guardrail": {}},
            user_id=user_id,
            session_id=session_id,
            turn_number=turn_number,
            user_input=user_input
        )
        
        return evaluation
    
    def check_output(
        self,
        agent_output: str,
        user_input: str,
        user_id: str,
        conversation_context: Optional[List[Dict[str, Any]]] = None,
        session_id: Optional[str] = None,
        turn_number: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Check agent output for toxicity, hallucination, and consistency.
        
        Args:
            agent_output: The agent's response
            user_input: The original user query
            user_id: User identifier
            conversation_context: Optional conversation history
            session_id: Optional session identifier
            turn_number: Optional turn number
        
        Returns:
            Guardrail evaluation result with action recommendation
        """
        evaluation = self.agent.evaluate_output(agent_output, user_input, conversation_context)
        
        # Log evaluation
        save_guardrail_evaluation(
            evaluation={"input_guardrail": {}, "output_guardrail": evaluation},
            user_id=user_id,
            session_id=session_id,
            turn_number=turn_number,
            user_input=user_input,
            agent_output=agent_output
        )
        
        return evaluation
    
    def check_turn(
        self,
        user_input: str,
        agent_output: str,
        user_id: str,
        conversation_context: Optional[List[Dict[str, Any]]] = None,
        session_id: Optional[str] = None,
        turn_number: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Check both input and output for a conversation turn.
        
        Args:
            user_input: The user's input message
            agent_output: The agent's response
            user_id: User identifier
            conversation_context: Optional conversation history
            session_id: Optional session identifier
            turn_number: Optional turn number
        
        Returns:
            Combined guardrail evaluation result
        """
        evaluation = self.agent.evaluate_turn(user_input, agent_output, conversation_context)
        
        # Log evaluation
        save_guardrail_evaluation(
            evaluation=evaluation,
            user_id=user_id,
            session_id=session_id,
            turn_number=turn_number,
            user_input=user_input,
            agent_output=agent_output
        )
        
        return evaluation

