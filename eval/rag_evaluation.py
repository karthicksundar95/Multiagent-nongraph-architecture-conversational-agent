"""
RAG Evaluation - Main interface for evaluating RAG retrievals.
"""

from typing import Dict, Any, List, Optional
from eval.llm_judge_rag_evaluation import RAGEvaluator
from eval.rag_evaluation_log import save_rag_evaluation


class RAGEvaluationRunner:
    """
    Main runner for RAG evaluations.
    Coordinates evaluation and logging.
    """
    
    def __init__(self, api_key: str | None = None, model: str = "gemini-2.0-flash"):
        self.evaluator = RAGEvaluator(api_key=api_key, model=model)
    
    def evaluate_and_log(
        self,
        query: str,
        retrieved_documents: List[str],
        k: int = 5,
        ground_truth_relevant: Optional[List[str]] = None,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
        turn_number: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Evaluate RAG retrieval and save results.
        
        Args:
            query: The search query
            retrieved_documents: List of retrieved document chunks
            k: Number of top-k results
            ground_truth_relevant: Optional ground truth relevant documents
            session_id: Optional session identifier
            user_id: Optional user identifier
            turn_number: Optional turn number
        
        Returns:
            Complete evaluation data including evaluation_id
        """
        
        # Run evaluation
        evaluation = self.evaluator.evaluate_retrieval(
            query=query,
            retrieved_documents=retrieved_documents,
            k=k,
            ground_truth_relevant=ground_truth_relevant
        )
        
        # Save evaluation
        evaluation_id = save_rag_evaluation(
            query=query,
            retrieved_documents=retrieved_documents,
            evaluation=evaluation,
            session_id=session_id,
            user_id=user_id,
            turn_number=turn_number
        )
        
        # Add evaluation_id to result
        evaluation["evaluation_id"] = evaluation_id
        
        return evaluation

