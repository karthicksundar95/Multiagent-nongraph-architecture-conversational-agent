import os
import json
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai.errors import ServerError
from typing import Dict, Any, List, Optional
from datetime import datetime

load_dotenv()


class RAGEvaluator:
    """
    LLM-as-a-Judge evaluator for RAG (Retrieval-Augmented Generation) systems.
    Evaluates retrieval quality, contradictions, and query coverage.
    """
    
    def __init__(self, api_key: str | None = None, model: str = "gemini-2.0-flash"):
        load_dotenv()
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found in environment or explicitly provided.")
        self.client = genai.Client(api_key=self.api_key)
        self.model = model
    
    def evaluate_retrieval(
        self,
        query: str,
        retrieved_documents: List[str],
        k: int = 5,
        ground_truth_relevant: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Evaluate RAG retrieval quality.
        
        Args:
            query: The search query
            retrieved_documents: List of retrieved document chunks
            k: Number of top-k results (for precision@k)
            ground_truth_relevant: Optional list of ground truth relevant document IDs/chunks
        
        Returns:
            Dictionary with evaluation metrics
        """
        
        # Calculate precision@k and hitrate if ground truth provided
        precision_at_k = None
        hitrate = None
        
        if ground_truth_relevant:
            precision_at_k = self._calculate_precision_at_k(
                retrieved_documents, ground_truth_relevant, k
            )
            hitrate = self._calculate_hitrate(
                retrieved_documents, ground_truth_relevant
            )
        
        # LLM-based evaluations
        relevance_scores = self._evaluate_relevance_llm(query, retrieved_documents)
        contradiction_flag = self._detect_contradictions_llm(retrieved_documents)
        query_coverage = self._evaluate_query_coverage_llm(query, retrieved_documents)
        
        evaluation = {
            "query": query,
            "retrieved_count": len(retrieved_documents),
            "k": k,
            "precision_at_k": precision_at_k,
            "hitrate": hitrate,
            "relevance_scores": relevance_scores,
            "contradiction_detected": contradiction_flag["has_contradiction"],
            "contradiction_details": contradiction_flag.get("details", contradiction_flag),
            "query_coverage": query_coverage,
            "evaluated_at": datetime.utcnow().isoformat() + "Z"
        }
        
        return evaluation
    
    def _calculate_precision_at_k(
        self,
        retrieved: List[str],
        ground_truth: List[str],
        k: int
    ) -> float:
        """Calculate precision@k: relevant docs in top k / k"""
        if not retrieved or k == 0:
            return 0.0
        
        top_k = retrieved[:k]
        relevant_in_top_k = sum(1 for doc in top_k if self._is_relevant(doc, ground_truth))
        return relevant_in_top_k / min(k, len(top_k))
    
    def _calculate_hitrate(
        self,
        retrieved: List[str],
        ground_truth: List[str]
    ) -> float:
        """Calculate hitrate: relevant docs retrieved / total relevant"""
        if not ground_truth:
            return 0.0
        
        relevant_retrieved = sum(1 for doc in retrieved if self._is_relevant(doc, ground_truth))
        return relevant_retrieved / len(ground_truth) if ground_truth else 0.0
    
    def _is_relevant(self, doc: str, ground_truth: List[str]) -> bool:
        """Check if document is in ground truth (simple string matching)"""
        # Extract chunk text (before [Source: ...])
        doc_text = doc.split("\n[Source:")[0].strip().lower()
        for gt in ground_truth:
            if gt.lower() in doc_text or doc_text in gt.lower():
                return True
        return False
    
    def _evaluate_relevance_llm(
        self,
        query: str,
        retrieved_documents: List[str]
    ) -> List[Dict[str, Any]]:
        """Use LLM to score relevance of each retrieved document."""
        
        prompt = f"""You are evaluating the relevance of retrieved documents for a search query.

Query: "{query}"

Retrieved Documents:
{self._format_documents_for_evaluation(retrieved_documents)}

For each document, rate its relevance to the query on a scale of 0-10, where:
- 10: Perfectly relevant, directly answers the query
- 7-9: Highly relevant, contains useful information
- 4-6: Somewhat relevant, tangentially related
- 1-3: Low relevance, minimal connection
- 0: Not relevant at all

Return a JSON array with one object per document:
```json
[
  {{"document_index": 0, "relevance_score": 8, "reasoning": "Directly addresses the query about..."}},
  {{"document_index": 1, "relevance_score": 6, "reasoning": "Related but not directly answering..."}}
]
```

Only return the JSON array, no additional text."""
        
        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt
            )
            raw_text = response.text.strip()
            
            # Extract JSON
            json_block = raw_text.split("```json")[1].split("```")[0].strip() if "```json" in raw_text else raw_text
            json_block = json_block.split("```")[0].strip() if "```" in json_block else json_block
            
            relevance_scores = json.loads(json_block)
            return relevance_scores
            
        except Exception as e:
            print(f"⚠️ Error evaluating relevance: {e}")
            # Return default scores
            return [
                {"document_index": i, "relevance_score": 5.0, "reasoning": "Evaluation failed"}
                for i in range(len(retrieved_documents))
            ]
    
    def _detect_contradictions_llm(
        self,
        retrieved_documents: List[str]
    ) -> Dict[str, Any]:
        """Use LLM to detect contradictions between retrieved documents."""
        
        if len(retrieved_documents) < 2:
            return {
                "has_contradiction": False,
                "details": "Need at least 2 documents to check for contradictions."
            }
        
        prompt = f"""You are analyzing retrieved documents for contradictions.

Documents:
{self._format_documents_for_evaluation(retrieved_documents)}

Check if any documents contradict each other in terms of:
- Factual claims
- Numerical data
- Categorical classifications
- Temporal information
- Causal relationships

Return JSON:
```json
{{
  "has_contradiction": true/false,
  "contradiction_pairs": [
    {{"doc1_index": 0, "doc2_index": 1, "contradiction": "Document 0 states X, but Document 1 states Y"}}
  ],
  "severity": "high/medium/low/none",
  "summary": "Brief summary of contradictions found"
}}
```

Only return the JSON object, no additional text."""
        
        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt
            )
            raw_text = response.text.strip()
            
            # Extract JSON
            json_block = raw_text.split("```json")[1].split("```")[0].strip() if "```json" in raw_text else raw_text
            json_block = json_block.split("```")[0].strip() if "```" in json_block else json_block
            
            contradiction_result = json.loads(json_block)
            
            # Ensure required fields
            contradiction_result.setdefault("has_contradiction", False)
            contradiction_result.setdefault("contradiction_pairs", [])
            contradiction_result.setdefault("severity", "none")
            contradiction_result.setdefault("summary", "No contradictions detected.")
            
            return contradiction_result
            
        except Exception as e:
            print(f"⚠️ Error detecting contradictions: {e}")
            return {
                "has_contradiction": False,
                "details": f"Contradiction detection failed: {str(e)}"
            }
    
    def _evaluate_query_coverage_llm(
        self,
        query: str,
        retrieved_documents: List[str]
    ) -> Dict[str, Any]:
        """Use LLM to evaluate how well retrieved documents cover the query intent."""
        
        prompt = f"""You are evaluating how well the retrieved documents cover the user's query intent.

Query: "{query}"

Retrieved Documents:
{self._format_documents_for_evaluation(retrieved_documents)}

Evaluate:
1. Coverage Score (0-10): How well do the documents collectively address all aspects of the query?
2. Missing Aspects: What parts of the query are not covered?
3. Redundancy: Are there unnecessary duplicate information?

Return JSON:
```json
{{
  "coverage_score": 8.5,
  "covered_aspects": ["aspect1", "aspect2"],
  "missing_aspects": ["aspect3"],
  "redundancy_level": "low/medium/high",
  "reasoning": "The documents cover X and Y well, but miss Z..."
}}
```

Only return the JSON object, no additional text."""
        
        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt
            )
            raw_text = response.text.strip()
            
            # Extract JSON
            json_block = raw_text.split("```json")[1].split("```")[0].strip() if "```json" in raw_text else raw_text
            json_block = json_block.split("```")[0].strip() if "```" in json_block else json_block
            
            coverage_result = json.loads(json_block)
            
            # Ensure required fields
            coverage_result.setdefault("coverage_score", 0.0)
            coverage_result.setdefault("covered_aspects", [])
            coverage_result.setdefault("missing_aspects", [])
            coverage_result.setdefault("redundancy_level", "unknown")
            coverage_result.setdefault("reasoning", "Coverage evaluation completed.")
            
            return coverage_result
            
        except Exception as e:
            print(f"⚠️ Error evaluating query coverage: {e}")
            return {
                "coverage_score": 0.0,
                "covered_aspects": [],
                "missing_aspects": ["Unknown"],
                "redundancy_level": "unknown",
                "reasoning": f"Coverage evaluation failed: {str(e)}"
            }
    
    def _format_documents_for_evaluation(self, documents: List[str]) -> str:
        """Format documents for LLM evaluation."""
        formatted = []
        for i, doc in enumerate(documents):
            # Extract chunk text (remove source info for cleaner evaluation)
            chunk_text = doc.split("\n[Source:")[0].strip()
            formatted.append(f"Document {i}:\n{chunk_text[:500]}...")  # Limit length
        return "\n\n".join(formatted)

