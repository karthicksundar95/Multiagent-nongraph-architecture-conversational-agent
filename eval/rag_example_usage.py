"""
Example usage of the RAG evaluation system.

This demonstrates how to evaluate RAG retrievals.
"""

from eval.rag_evaluation import RAGEvaluationRunner


def example_rag_evaluation():
    """Example: Evaluate a RAG retrieval."""
    runner = RAGEvaluationRunner()
    
    # Example query and retrieved documents (as returned by search_stored_documents_rag)
    query = "What are the BHK variants available in DLF Camelia?"
    retrieved_docs = [
        "DLF Camelia offers 3BHK, 4BHK, and 5BHK configurations.\n[Source: dlf.md, ID: dlf_0]",
        "The project is located in Gurgaon with premium amenities.\n[Source: dlf.md, ID: dlf_1]",
        "Pricing starts from 2.5 Cr for 3BHK units.\n[Source: dlf.md, ID: dlf_2]",
        "Nearby schools and hospitals are available.\n[Source: dlf.md, ID: dlf_3]",
        "DLF Camelia has excellent connectivity.\n[Source: dlf.md, ID: dlf_4]"
    ]
    
    # Optional: Ground truth (if you know which docs should be retrieved)
    ground_truth = [
        "DLF Camelia offers 3BHK, 4BHK, and 5BHK configurations."
    ]
    
    # Evaluate and log
    evaluation = runner.evaluate_and_log(
        query=query,
        retrieved_documents=retrieved_docs,
        k=5,
        ground_truth_relevant=ground_truth,
        session_id="session123",
        user_id="user456",
        turn_number=1
    )
    
    print("\n=== RAG Evaluation Results ===")
    print(f"Precision@5: {evaluation.get('precision_at_k', 'N/A')}")
    print(f"Hitrate: {evaluation.get('hitrate', 'N/A')}")
    print(f"Contradiction Detected: {evaluation.get('contradiction_detected', False)}")
    print(f"Coverage Score: {evaluation.get('query_coverage', {}).get('coverage_score', 'N/A')}")
    print(f"Evaluation ID: {evaluation.get('evaluation_id', 'N/A')}")


def example_without_ground_truth():
    """Example: Evaluate without ground truth (LLM-only evaluation)."""
    runner = RAGEvaluationRunner()
    
    query = "Explain quantum computing"
    retrieved_docs = [
        "Quantum computing uses quantum bits or qubits.\n[Source: quantum.pdf, ID: qc_0]",
        "Classical computers use binary bits.\n[Source: quantum.pdf, ID: qc_1]"
    ]
    
    # No ground truth - only LLM-based evaluation
    evaluation = runner.evaluate_and_log(
        query=query,
        retrieved_documents=retrieved_docs,
        k=5,
        session_id="session789"
    )
    
    print("\n=== LLM-Based RAG Evaluation ===")
    print(f"Relevance Scores: {evaluation.get('relevance_scores', [])}")
    print(f"Contradiction: {evaluation.get('contradiction_detected', False)}")
    print(f"Coverage: {evaluation.get('query_coverage', {})}")


if __name__ == "__main__":
    print("=== RAG Evaluation Examples ===\n")
    
    # Example 1: With ground truth
    print("Example 1: Evaluation with ground truth")
    example_rag_evaluation()
    
    # Example 2: Without ground truth (LLM-only)
    print("\n\nExample 2: LLM-only evaluation")
    example_without_ground_truth()

