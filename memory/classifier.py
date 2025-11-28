import os
import json
from dotenv import load_dotenv
from openai import OpenAI
from typing import Dict, Any, Literal

load_dotenv(override=True)  # Override system env vars with .env file


class MemoryTypeClassifier:
    """
    LLM-based memory type classifier.
    Classifies user input and agent output into memory categories.
    """
    
    def __init__(self, api_key: str | None = None, model: str = "gpt-4o-mini"):
        load_dotenv(override=True)  # Override system env vars with .env file
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not found in environment or explicitly provided.")
        # Ensure model is OpenAI compatible
        if not model.startswith("gpt-") and not model.startswith("o1-"):
            model = "gpt-4o-mini"  # Default to OpenAI model
        self.client = OpenAI(api_key=self.api_key)
        self.model = model
    
    def classify(
        self,
        user_input: str,
        agent_output: str
    ) -> Dict[str, Any]:
        """
        Classify the input/output pair into memory type.
        
        Args:
            user_input: The user's input message
            agent_output: The agent's response
        
        Returns:
            Dictionary with classification result
        """
        
        prompt = self._build_classification_prompt(user_input, agent_output)
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7
            )
            raw_text = response.choices[0].message.content.strip()
            
            # Extract JSON
            json_block = raw_text.split("```json")[1].split("```")[0].strip() if "```json" in raw_text else raw_text
            json_block = json_block.split("```")[0].strip() if "```" in json_block else json_block
            
            classification = json.loads(json_block)
            
            # Validate classification
            valid_types = ["user_preference", "factual_info", "not_useful"]
            memory_type = classification.get("memory_type", "not_useful")
            if memory_type not in valid_types:
                memory_type = "not_useful"
            
            return {
                "memory_type": memory_type,
                "confidence": classification.get("confidence", 0.5),
                "reasoning": classification.get("reasoning", ""),
                "user_input": user_input,
                "agent_output": agent_output
            }
            
        except Exception as e:
            print(f"⚠️ Error in memory classification: {e}")
            return {
                "memory_type": "not_useful",
                "confidence": 0.0,
                "reasoning": f"Classification failed: {str(e)}",
                "user_input": user_input,
                "agent_output": agent_output
            }
    
    def _build_classification_prompt(self, user_input: str, agent_output: str) -> str:
        """Build the classification prompt for the LLM."""
        
        prompt = f"""You are a memory classification system for a conversational AI agent. Your task is to classify user input and agent output pairs into memory categories.

### Classification Categories:

1. **user_preference**: 
   - User explicitly states preferences, likes, dislikes, personal choices, interests, hobbies, profession, or personal information
   - Keywords: "I like", "I love", "I prefer", "I enjoy", "I am", "I'm a", "I work as", "I'm interested in", "I hate", "I don't like"
   - Personal information: profession, job title, interests, hobbies, favorite things, preferences
   - Examples: 
     * "I prefer dark mode"
     * "I like Python over Java"
     * "I am a data scientist"
     * "I love playing with data"
     * "I love eating ice cream"
     * "I'm a software engineer"
     * "I enjoy reading books"
     * "Don't send me emails"
   - User's personal settings, preferences, or identity information that should be remembered for future interactions

2. **factual_info**:
   - Factual information, knowledge, or data that could be useful in future conversations
   - Tool outputs, research results, factual answers
   - Information that could help answer future questions
   - Examples: "The capital of France is Paris", "DLF Camelia has 3BHK, 4BHK variants", tool execution results

3. **not_useful**:
   - Casual conversation, greetings, one-time questions with no lasting value
   - Transient information that doesn't need to be remembered
   - Examples: "Hello", "Thanks", "What's the weather today?" (if just asking once)
   - Simple acknowledgments without personal information

### User Input:
{user_input}

### Agent Output:
{agent_output}

### Instructions:

Classify this conversation turn into ONE of the three categories above. Consider:
- Does the user express a preference, interest, profession, or personal information that should be remembered? (→ user_preference)
- Does the agent provide factual information that could be useful later? (→ factual_info)
- Is this just casual conversation with no lasting value? (→ not_useful)

**IMPORTANT**: If the user mentions their profession, interests, hobbies, likes, or any personal information, classify it as "user_preference" even if it's mixed with casual conversation.

Return your classification in JSON format:
```json
{{
  "memory_type": "user_preference" | "factual_info" | "not_useful",
  "confidence": <float 0-1>,
  "reasoning": "<brief explanation of why this classification>"
}}
```

Only return the JSON object, no additional text."""
        
        return prompt

