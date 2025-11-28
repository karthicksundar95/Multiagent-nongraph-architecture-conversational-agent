"""
Memory Manager - Orchestrates memory classification and writing.
Main interface for the memory system.
"""

from typing import Dict, Any, Optional
from memory.classifier import MemoryTypeClassifier
from memory.writer import MemoryWriter


class MemoryManager:
    """
    Main memory manager that coordinates classification and writing.
    """
    
    def __init__(self, api_key: str | None = None, model: str = "gpt-4o-mini"):
        # Use OpenAI models only - ensure model is OpenAI compatible
        if not model.startswith("gpt-") and not model.startswith("o1-"):
            model = "gpt-4o-mini"  # Default to OpenAI model
        self.classifier = MemoryTypeClassifier(api_key=api_key, model=model)
        self.writer = MemoryWriter(api_key=api_key, model=model)
    
    def process_turn(
        self,
        user_input: str,
        agent_output: str,
        user_id: str,
        session_id: Optional[str] = None,
        turn_number: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Process a conversation turn: classify and write to appropriate memory stores.
        
        Args:
            user_input: User's input message
            agent_output: Agent's response
            user_id: User identifier
            session_id: Optional session identifier
            turn_number: Optional turn number
        
        Returns:
            Dictionary with processing results
        """
        
        # Step 1: Classify
        classification = self.classifier.classify(user_input, agent_output)
        
        # Step 2: Write based on classification
        write_result = self.writer.write_memory(
            classification=classification,
            user_id=user_id,
            session_id=session_id,
            turn_number=turn_number
        )
        
        return {
            "classification": classification,
            "write_result": write_result
        }

