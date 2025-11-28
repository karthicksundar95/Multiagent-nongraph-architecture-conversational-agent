"""
RAG Quality Evaluator - Evaluates correctness, relevance, and completeness of RAG retrievals.
"""

import os
import json
import re
from dotenv import load_dotenv
from openai import OpenAI
from typing import Dict, Any, List, Optional

load_dotenv(override=True)


class RAGQualityEvaluator:
    """
    Evaluates RAG retrieval quality on correctness, relevance, and completeness.
    """
    
    def __init__(self, api_key: str | None = None, model: str = "gpt-4o-mini"):
        load_dotenv(override=True)
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not found in environment or explicitly provided.")
        self.client = OpenAI(api_key=self.api_key)
        self.model = model
    
    def evaluate_retrieval(
        self,
        query: str,
        retrieved_items: List[str],
        retrieval_type: str = "memory"  # "memory" or "document"
    ) -> Dict[str, Any]:
        """
        Evaluate RAG retrieval quality.
        
        Args:
            query: The original user query
            retrieved_items: List of retrieved items (memory summaries or document chunks)
            retrieval_type: Type of retrieval ("memory" or "document")
        
        Returns:
            Dictionary with correctness, relevance, completeness scores (0-10 each)
            and overall_rag_score (average of the three)
        """
        if not retrieved_items:
            return {
                "correctness": 0.0,
                "relevance": 0.0,
                "completeness": 0.0,
                "overall_rag_score": 0.0,
                "notes": "No items retrieved"
            }
        
        # Combine retrieved items into a single text
        retrieved_text = "\n\n".join([f"[{i+1}] {item}" for i, item in enumerate(retrieved_items[:5])])  # Limit to top 5
        
        prompt = f"""You are evaluating the quality of a RAG (Retrieval-Augmented Generation) retrieval system.

### User Query:
{query}

### Retrieved Items ({retrieval_type} RAG):
{retrieved_text}

### Evaluation Criteria:

1. **Correctness** (0-10): Are the retrieved items factually accurate and correct? Do they contain true information?
2. **Relevance** (0-10): How relevant are the retrieved items to the user's query? Do they directly address what the user is asking?
3. **Completeness** (0-10): Do the retrieved items provide complete information to answer the query, or are important details missing?

### Instructions:

Evaluate the retrieval quality on all 3 criteria. Provide:
- A score (0-10) for each criterion
- An overall_rag_score (0-10) that is the average of correctness, relevance, and completeness
- Brief notes explaining your scores

Return your evaluation in the following JSON format:

```json
{{
  "correctness": <float 0-10>,
  "relevance": <float 0-10>,
  "completeness": <float 0-10>,
  "overall_rag_score": <float 0-10>,
  "notes": "<brief explanation>"
}}
```

Be strict but fair. Consider whether the retrieved items would help answer the user's query."""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3
            )
            
            raw_text = response.choices[0].message.content.strip()
            
            # Extract JSON
            json_match = re.search(r"```json\s*(\{.*?\})\s*```", raw_text, re.DOTALL)
            if json_match:
                json_block = json_match.group(1)
            else:
                json_match = re.search(r"(\{.*?\})", raw_text, re.DOTALL)
                json_block = json_match.group(1) if json_match else raw_text
            
            evaluation = json.loads(json_block)
            
            # Validate and set defaults
            evaluation.setdefault("correctness", 0.0)
            evaluation.setdefault("relevance", 0.0)
            evaluation.setdefault("completeness", 0.0)
            
            # Calculate overall_rag_score as average
            if "overall_rag_score" not in evaluation:
                evaluation["overall_rag_score"] = (
                    evaluation["correctness"] + 
                    evaluation["relevance"] + 
                    evaluation["completeness"]
                ) / 3.0
            
            evaluation.setdefault("notes", "")
            evaluation["retrieval_type"] = retrieval_type
            
            return evaluation
            
        except Exception as e:
            print(f"⚠️ RAG evaluation failed: {e}")
            return {
                "correctness": 0.0,
                "relevance": 0.0,
                "completeness": 0.0,
                "overall_rag_score": 0.0,
                "notes": f"Evaluation failed: {str(e)}",
                "retrieval_type": retrieval_type
            }

