"""
Summarization Agent - Summarizes queries and responses for memory storage.
"""

import os
import json
from dotenv import load_dotenv
from openai import OpenAI
from typing import Dict, Optional, Any

load_dotenv(override=True)


class SummarizationAgent:
    """
    LLM-based agent for summarizing text, specifically for user queries,
    agent responses, and final outputs.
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
    
    def summarize_query(self, user_query: str, memory_type: Optional[str] = None) -> str:
        """
        Summarize a user query.
        
        Args:
            user_query: The user's query text
            memory_type: Optional memory type context
        
        Returns:
            Summarized query
        """
        prompt = f"""Summarize the following user query concisely while preserving all key information and intent.

User Query:
{user_query}

Create a summary that:
- Preserves the core intent and key details
- Is concise but complete
- Can be used to understand what the user asked in future conversations

Return ONLY the summary text, no additional explanation."""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"⚠️ Query summarization failed: {e}")
            return user_query[:200] + "..." if len(user_query) > 200 else user_query
    
    def summarize_response(self, agent_response: str, memory_type: Optional[str] = None) -> str:
        """
        Summarize an agent response.
        
        Args:
            agent_response: The agent's response text
            memory_type: Optional memory type context
        
        Returns:
            Summarized response
        """
        prompt = f"""Summarize the following agent response concisely while preserving all key information and outcomes.

Agent Response:
{agent_response}

Create a summary that:
- Preserves the core answer, solution, or outcome
- Is concise but complete
- Can be used to understand what was provided in future conversations

Return ONLY the summary text, no additional explanation."""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"⚠️ Response summarization failed: {e}")
            return agent_response[:200] + "..." if len(agent_response) > 200 else agent_response
    
    def summarize_pair(self, user_query: str, agent_response: str, memory_type: Optional[str] = None) -> Dict[str, str]:
        """
        Summarize both query and response separately.
        
        Args:
            user_query: The user's query text
            agent_response: The agent's response text
            memory_type: Optional memory type context
        
        Returns:
            Dictionary with 'query_summary' and 'response_summary'
        """
        query_summary = self.summarize_query(user_query, memory_type)
        response_summary = self.summarize_response(agent_response, memory_type)
        
        return {
            "query_summary": query_summary,
            "response_summary": response_summary
        }
    
    def summarize_final_output(self, perception_output: str, original_query: str, context: Optional[Dict[str, Any]] = None) -> str:
        """
        Extract the final result/answer from the agent's output.
        This summary is for internal use by the responder agent - it should contain only the final result/answer,
        not the process or steps taken.
        
        Args:
            perception_output: The output from perception or execution
            original_query: The original user query
            context: Optional context dictionary
        
        Returns:
            Extracted final result/answer (not the process)
        """
        context_str = ""
        if context:
            context_str = f"\nContext:\n{json.dumps(context, indent=2)}"
        
        # Check if solution_summary is available in context (it contains the actual answer)
        solution_summary = ""
        if context and "solution_summary" in context and context["solution_summary"]:
            solution_summary = context["solution_summary"]
            # If solution_summary exists and is not "Not ready yet", use it directly
            if solution_summary and solution_summary.strip() and solution_summary.strip() != "Not ready yet":
                return solution_summary.strip()
        
        prompt = f"""Extract ONLY the final result or answer from the agent's work. This will be used by another agent to generate a natural response to the user.

Original User Query:
{original_query}

Agent Output/Result:
{perception_output}{context_str}

CRITICAL INSTRUCTIONS:
- The user asked a specific question. Extract ONLY the direct answer to that question.
- If the output contains reasoning about the process (e.g., "The step provided...", "This step successfully..."), IGNORE it.
- Look for the actual factual answer, numerical value, or specific information requested.
- If you see phrases like "The step provided a complete summary" or "This step successfully extracted", these are NOT the answer - they describe the process.
- Extract the actual data, fact, or result that answers the user's query.

Extract ONLY the final result or answer:
- Do NOT include the process, steps, or how the result was obtained
- Do NOT include phrases like "To find...", "We get...", "When we calculate...", "I found that...", "The step provided...", "This step successfully..."
- Extract ONLY the actual answer, result, or solution
- Preserve important numerical values, facts, or data points
- If the query asked for a calculation, extract just the final number/result
- If the query asked for information, extract just the key facts/answer

Return ONLY the extracted result/answer, no process description."""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3  # Lower temperature for more focused extraction
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"⚠️ Final output summarization failed: {e}")
            return perception_output

