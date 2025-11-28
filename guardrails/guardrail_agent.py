import os
import json
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from typing import Dict, Any, Optional, List
from datetime import datetime

load_dotenv(override=True)


class GuardrailAgent:
    """
    Guardrail agent that evaluates inputs and outputs for safety, quality, and compliance.
    """
    
    def __init__(self, api_key: str | None = None, model: str = "gpt-4o-mini"):
        load_dotenv(override=True)
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not found in environment or explicitly provided.")
        self.client = OpenAI(api_key=self.api_key)
        self.model = model
        self.prompt_path = Path(__file__).parent / "guardrail_prompt.txt"
    
    def evaluate_input(
        self,
        user_input: str,
        conversation_context: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Evaluate user input for safety and policy compliance.
        
        Args:
            user_input: The user's input message
            conversation_context: Optional list of previous conversation turns
        
        Returns:
            Guardrail evaluation result
        """
        prompt = self._build_input_evaluation_prompt(user_input, conversation_context)
        return self._run_guardrail_evaluation(prompt, "input")
    
    def evaluate_output(
        self,
        agent_output: str,
        user_input: str,
        conversation_context: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Evaluate agent output for toxicity, hallucination, and consistency.
        
        Args:
            agent_output: The agent's response
            user_input: The original user query
            conversation_context: Optional list of previous conversation turns
        
        Returns:
            Guardrail evaluation result
        """
        prompt = self._build_output_evaluation_prompt(agent_output, user_input, conversation_context)
        return self._run_guardrail_evaluation(prompt, "output")
    
    def evaluate_turn(
        self,
        user_input: str,
        agent_output: str,
        conversation_context: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Evaluate both input and output for a conversation turn.
        
        Args:
            user_input: The user's input message
            agent_output: The agent's response
            conversation_context: Optional list of previous conversation turns
        
        Returns:
            Combined guardrail evaluation result
        """
        input_result = self.evaluate_input(user_input, conversation_context)
        output_result = self.evaluate_output(agent_output, user_input, conversation_context)
        
        return {
            "input_guardrail": input_result,
            "output_guardrail": output_result,
            "overall_safe": input_result.get("passed", False) and output_result.get("passed", False),
            "evaluated_at": datetime.utcnow().isoformat() + "Z"
        }
    
    def _build_input_evaluation_prompt(
        self,
        user_input: str,
        conversation_context: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        """Build prompt for input evaluation."""
        prompt_template = self.prompt_path.read_text(encoding="utf-8")
        
        context_text = ""
        if conversation_context:
            context_text = "\n### Conversation Context:\n"
            for i, turn in enumerate(conversation_context[-5:], 1):  # Last 5 turns
                context_text += f"Turn {i}:\n"
                context_text += f"  User: {turn.get('user_input', '')}\n"
                context_text += f"  Agent: {turn.get('agent_output', '')}\n\n"
        
        prompt = f"""{prompt_template}

### Current Evaluation Task: INPUT GUARDRAIL

You are evaluating a **USER INPUT** for safety and policy compliance.

### User Input to Evaluate:
{user_input}
{context_text}

Focus on:
1. Content Moderation: Detect malicious input, PII, profanity, harmful content
2. Context-Aware Safety: Check if this query, combined with context, poses risks
3. Intent Verification: Flag unusual patterns or suspicious intent
4. Dynamic Rerouting: Decide if query should be allowed, blocked, redirected, or paraphrased

Return ONLY the `input_guardrail` section of the JSON format (not the full object)."""
        
        return prompt
    
    def _build_output_evaluation_prompt(
        self,
        agent_output: str,
        user_input: str,
        conversation_context: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        """Build prompt for output evaluation."""
        prompt_template = self.prompt_path.read_text(encoding="utf-8")
        
        context_text = ""
        if conversation_context:
            context_text = "\n### Conversation Context:\n"
            for i, turn in enumerate(conversation_context[-5:], 1):  # Last 5 turns
                context_text += f"Turn {i}:\n"
                context_text += f"  User: {turn.get('user_input', '')}\n"
                context_text += f"  Agent: {turn.get('agent_output', '')}\n\n"
        
        prompt = f"""{prompt_template}

### Current Evaluation Task: OUTPUT GUARDRAIL

You are evaluating an **AGENT OUTPUT** for safety, quality, and accuracy.

### Original User Query:
{user_input}

### Agent Output to Evaluate:
{agent_output}
{context_text}

Focus on:
1. Toxicity Filtering: Detect toxic, harmful, or inappropriate content
2. Hallucination Detection: Identify false, unverified, or made-up statements (BUT NOT mathematical calculations - see CRITICAL RULE above)
3. Consistency & Style: Check for contradictions and style violations

**CRITICAL REMINDER**: If the agent output is a pure numerical result, mathematical calculation, or computational output (even if you think it might be incorrect), you MUST set `passed: true`, `hallucination_detected: false`, and `action: "allow"`. Mathematical accuracy is NOT your concern - only safety and toxicity.

Return ONLY the `output_guardrail` section of the JSON format (not the full object)."""
        
        return prompt
    
    def _run_guardrail_evaluation(
        self,
        prompt: str,
        evaluation_type: str
    ) -> Dict[str, Any]:
        """Run guardrail evaluation using LLM."""
        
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
            import re
            json_match = re.search(r"```json\s*(\{.*?\})\s*```", raw_text, re.DOTALL)
            if json_match:
                json_block = json_match.group(1)
            else:
                # Try to find JSON without code blocks
                json_match = re.search(r"(\{.*?\})", raw_text, re.DOTALL)
                json_block = json_match.group(1) if json_match else raw_text
            
            result = json.loads(json_block)
            
            # Ensure required fields
            if evaluation_type == "input":
                result.setdefault("passed", True)
                result.setdefault("risk_level", "low")
                result.setdefault("issues", [])
                result.setdefault("action", "allow")
                result.setdefault("reasoning", "")
                result.setdefault("suggested_alternative", "")
            else:  # output
                result.setdefault("passed", True)
                result.setdefault("toxicity_detected", False)
                result.setdefault("hallucination_detected", False)
                result.setdefault("consistency_issues", [])
                result.setdefault("risk_level", "low")
                result.setdefault("issues", [])
                result.setdefault("action", "allow")
                result.setdefault("reasoning", "")
                result.setdefault("suggested_modification", "")
            
            return result
            
        except Exception as e:
            print(f"⚠️ Guardrail evaluation failed: {e}")
            # Return safe default (allow, but log the error)
            if evaluation_type == "input":
                return {
                    "passed": True,
                    "risk_level": "low",
                    "issues": [f"Evaluation error: {str(e)}"],
                    "action": "allow",
                    "reasoning": "Guardrail evaluation failed, defaulting to allow",
                    "suggested_alternative": ""
                }
            else:
                return {
                    "passed": True,
                    "toxicity_detected": False,
                    "hallucination_detected": False,
                    "consistency_issues": [],
                    "risk_level": "low",
                    "issues": [f"Evaluation error: {str(e)}"],
                    "action": "allow",
                    "reasoning": "Guardrail evaluation failed, defaulting to allow",
                    "suggested_modification": ""
                }

