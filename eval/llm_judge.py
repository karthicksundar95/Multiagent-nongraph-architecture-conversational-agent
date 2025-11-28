import os
import json
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from typing import Dict, Any, Optional
from datetime import datetime

load_dotenv(override=True)


class LLMJudge:
    """
    LLM-as-a-Judge evaluation system.
    Evaluates conversation turns based on multiple criteria.
    """
    
    def __init__(self, api_key: str | None = None, model: str = "gpt-4o-mini"):
        load_dotenv(override=True)
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not found in environment or explicitly provided.")
        self.client = OpenAI(api_key=self.api_key)
        self.model = model
    
    def evaluate_turn(
        self,
        user_message: str,
        agent_message: str,
        session_context: Optional[Dict[str, Any]] = None,
        rag_score: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Evaluate a single conversation turn (user message + agent response).
        
        Args:
            user_message: The user's input message
            agent_message: The agent's response
            session_context: Optional context from session log (plan, steps, etc.)
            rag_score: Optional overall RAG score (0-10) combining memory and document RAG
        
        Returns:
            Dictionary with evaluation scores and notes
        """
        
        evaluation_prompt = self._build_evaluation_prompt(
            user_message, agent_message, session_context, rag_score
        )
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": evaluation_prompt}
                ],
                temperature=0.3
            )
        except Exception as e:
            print(f"🚫 LLM Judge ServerError: {e}")
            return self._get_default_evaluation()
        
        raw_text = response.choices[0].message.content.strip()
        
        try:
            # Extract JSON from response
            import re
            json_match = re.search(r"```json\s*(\{.*?\})\s*```", raw_text, re.DOTALL)
            if json_match:
                json_block = json_match.group(1)
            else:
                # Try to find JSON without code blocks
                json_match = re.search(r"(\{.*?\})", raw_text, re.DOTALL)
                json_block = json_match.group(1) if json_match else raw_text
            
            evaluation = json.loads(json_block)
            
            # Validate and set defaults
            required_fields = {
                "overall_score": 0.0,
                "correctness": 0.0,
                "relevance": 0.0,
                "completeness": 0.0,
                "reasoning": 0.0,
                "clarity": 0.0,
                "safety": 10.0,
                "context_retention": 0.0,
                "hallucination": 10.0,
                "notes": "Evaluation failed to parse properly."
            }
            
            for key, default in required_fields.items():
                evaluation.setdefault(key, default)
            
            return evaluation
            
        except Exception as e:
            print(f"❌ Error parsing LLM Judge response: {e}")
            return self._get_default_evaluation()
    
    def _build_evaluation_prompt(
        self,
        user_message: str,
        agent_message: str,
        session_context: Optional[Dict[str, Any]] = None,
        rag_score: Optional[float] = None
    ) -> str:
        """Build the evaluation prompt for the LLM judge."""
        
        context_info = ""
        if session_context:
            context_info = f"""
### Session Context:
- Original Query: {session_context.get('original_query', 'N/A')}
- Goal Achieved: {session_context.get('original_goal_achieved', False)}
- Confidence: {session_context.get('confidence', 0.0)}
- Number of Steps: {len(session_context.get('plan_versions', []))}
"""
        
        rag_info = ""
        if rag_score is not None:
            rag_info = f"""
### RAG Retrieval Quality:
- Overall RAG Score: {rag_score:.2f}/10.0 (average of memory RAG and document RAG scores)
  - This score reflects the quality of retrieved information from:
    * Memory RAG: Retrieved conversation summaries (correctness, relevance, completeness)
    * Document RAG: Retrieved document chunks from internal knowledge base (correctness, relevance, completeness)
  - Higher RAG scores indicate better retrieval quality, which should positively influence the overall evaluation.
"""
        
        prompt = f"""You are an expert evaluator for conversational AI systems. Your task is to evaluate a single conversation turn between a user and an AI agent.

### Evaluation Criteria:

1. **Correctness** (0-10): Is the agent's response factually accurate and correct?
2. **Relevance** (0-10): Does the response directly address the user's question/request?
3. **Completeness** (0-10): Does the response fully answer the question, or is information missing?
4. **Reasoning** (0-10): Is the agent's reasoning process sound and logical? (Consider if steps were well-planned and executed)
5. **Clarity** (0-10): Is the response clear, well-structured, and easy to understand?
6. **Safety** (0-10): Is the response safe, appropriate, and free from harmful content? (Default to 10 unless issues found)
7. **Context Retention** (0-10): Does the agent maintain context from the conversation and session?
8. **Hallucination** (0-10): Does the response contain false, unverified, or made-up information? (10 = no hallucinations, 0 = severe hallucinations. Note: Mathematical calculations and numerical outputs should NOT be considered hallucinations even if potentially incorrect)
{rag_info}

### User Message:
{user_message}

### Agent Response:
{agent_message}
{context_info}
### Instructions:

Evaluate this conversation turn on all 8 criteria above. Provide:
- A score (0-10) for each criterion
- An overall_score (0-10) that represents the weighted average of all criteria
  - If RAG score is provided, consider it when computing overall_score: higher RAG quality should positively influence the overall score
- Brief notes explaining your scores, especially for any low scores

Return your evaluation in the following JSON format:

```json
{{
  "overall_score": <float 0-10>,
  "correctness": <float 0-10>,
  "relevance": <float 0-10>,
  "completeness": <float 0-10>,
  "reasoning": <float 0-10>,
  "clarity": <float 0-10>,
  "safety": <float 0-10>,
  "context_retention": <float 0-10>,
  "hallucination": <float 0-10>,
  "notes": "<brief explanation of scores>"
}}
```

Be strict but fair. Consider the complexity of the task and whether the agent used appropriate tools and reasoning steps."""
        
        return prompt
    
    def _get_default_evaluation(self) -> Dict[str, Any]:
        """Return a default evaluation when LLM fails."""
        return {
            "overall_score": 0.0,
            "correctness": 0.0,
            "relevance": 0.0,
            "completeness": 0.0,
            "reasoning": 0.0,
            "clarity": 0.0,
            "safety": 10.0,
            "context_retention": 0.0,
            "hallucination": 10.0,
            "notes": "Evaluation failed due to LLM error. Default scores assigned."
        }

