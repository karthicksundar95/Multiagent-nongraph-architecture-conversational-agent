"""
Responder Agent - Generates natural conversational responses based on user query and summarized output.
"""

import os
from dotenv import load_dotenv
from openai import OpenAI
from typing import Optional, Dict, Any

load_dotenv(override=True)


class ResponderAgent:
    """
    LLM-based agent that generates natural, conversational responses to users.
    Takes the original user query and a summary from the summarizer agent,
    then generates an appropriate response.
    """
    
    def __init__(self, api_key: str | None = None, model: str = "gpt-4o-mini"):
        load_dotenv(override=True)
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not found in environment or explicitly provided.")
        # Ensure model is OpenAI compatible
        if not model.startswith("gpt-") and not model.startswith("o1-"):
            model = "gpt-4o-mini"  # Default to OpenAI model
        self.client = OpenAI(api_key=self.api_key)
        self.model = model
    
    def generate_response(
        self,
        user_query: str,
        summary: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Generate a natural conversational response based on the user's query and the summarized output.
        
        Args:
            user_query: The original user query
            summary: The summarized output from the summarizer agent
            context: Optional context dictionary (e.g., confidence, reasoning)
        
        Returns:
            Natural conversational response to the user
        """
        context_str = ""
        if context:
            context_parts = []
            if "confidence" in context:
                context_parts.append(f"Confidence: {context['confidence']}")
            if "reasoning" in context:
                context_parts.append(f"Reasoning: {context['reasoning']}")
            if context.get("partial_response", False):
                context_parts.append("Note: This is a partial response based on executed steps. The full goal may not have been achieved.")
            if context_parts:
                context_str = f"\n\nAdditional Context:\n" + "\n".join(context_parts)
        
        prompt = f"""You are a helpful AI assistant. Generate a natural, direct response to the user's query using the final result provided.

User's Query:
{user_query}

Final Result/Answer (from agent's work):
{summary}{context_str}

CRITICAL INSTRUCTIONS:
- The summary above contains the answer to the user's query. Extract and present ONLY that answer.
- If the summary contains process descriptions (e.g., "The step provided...", "This step successfully..."), IGNORE those parts.
- Focus on the actual factual answer, numerical value, or specific information that directly answers the user's question.
- The user wants the answer, not a description of how it was obtained.

Instructions:
- Provide a direct, conversational answer to the user's query
- Use ONLY the actual answer/result from the summary above (ignore any process descriptions)
- Be natural, friendly, and concise
- Do NOT describe the process or steps taken - just give the answer
- Do NOT use phrases like "To find...", "We calculated...", "When we...", "I found that...", "The step provided...", "This step successfully..."
- If the user asked for a calculation, give them the result directly
- If the user asked a question, answer it directly using the result
- Match the tone of the user's query (casual for casual, formal for formal)
- Keep it brief and to the point

Return ONLY your direct response to the user with the actual answer."""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7  # Slightly higher for more natural responses
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"⚠️ Response generation failed: {e}")
            # Fallback to a simple response based on the summary
            return summary

