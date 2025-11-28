import os
import json
import uuid
import datetime
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from typing import Literal

class Perception:
    def __init__(self, perception_prompt_path: str, api_key: str | None = None, model: str = "gpt-4o-mini"):
        load_dotenv(override=True)  # Override system env vars with .env file
        self.api_key = api_key or os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY or GEMINI_API_KEY not found in environment or explicitly provided.")
        self.client = OpenAI(api_key=self.api_key)
        self.model = model
        self.perception_prompt_path = perception_prompt_path

    def build_perception_input(
        self,
        raw_input: str,
        memory: list,
        current_plan: str = "",
        snapshot_type: str = "user_query",
        user_preferences: list = None,
        long_term_memory: list = None,
        short_term_memory: list = None
    ) -> dict:
        """
        Build perception input with various memory types.
        
        Args:
            raw_input: The raw input text
            memory: Legacy memory (from session logs)
            current_plan: Current plan text
            snapshot_type: Type of snapshot
            user_preferences: List of user preferences
            long_term_memory: List of long-term memory entries (top 5 relevant)
            short_term_memory: List of short-term buffer entries (last 3 conversations)
        """
        # Legacy memory excerpt (from session logs)
        if memory:
            memory_excerpt = {
                f"memory_{i+1}": {
                    "query": res["query"],
                    "result_requirement": res["result_requirement"],
                    "solution_summary": res["solution_summary"]
                }
                for i, res in enumerate(memory)}
        else:
            memory_excerpt = {}
        
        # Format user preferences
        user_preferences_formatted = []
        if user_preferences:
            for pref in user_preferences:
                user_preferences_formatted.append({
                    "preference": pref.get("text", ""),
                    "created_at": pref.get("created_at", "")
                })
        
        # Format long-term memory (top 5 relevant)
        long_term_formatted = []
        if long_term_memory:
            for mem in long_term_memory[:5]:  # Top 5
                # Memory entries have query_summary and response_summary, not text
                query_summary = mem.get("query_summary", "")
                response_summary = mem.get("response_summary", "")
                # Combine into a readable fact format
                fact_text = f"Q: {query_summary}\nA: {response_summary}" if query_summary and response_summary else (query_summary or response_summary or "")
                long_term_formatted.append({
                    "fact": fact_text,
                    "query": query_summary,
                    "response": response_summary,
                    "turn_number": mem.get("turn_number", 0),
                    "timestamp": mem.get("timestamp", "")
                })
        
        # Format short-term memory (last 3 conversations, rolling window)
        short_term_formatted = []
        if short_term_memory:
            for mem in short_term_memory[-3:]:  # Last 3 (rolling window)
                # Memory entries have query_summary and response_summary, not text
                query_summary = mem.get("query_summary", "")
                response_summary = mem.get("response_summary", "")
                # Combine into a readable fact format
                fact_text = f"Q: {query_summary}\nA: {response_summary}" if query_summary and response_summary else (query_summary or response_summary or "")
                short_term_formatted.append({
                    "fact": fact_text,
                    "query": query_summary,
                    "response": response_summary,
                    "turn_number": mem.get("turn_number", 0),
                    "timestamp": mem.get("timestamp", "")
                })

        return {
            "run_id": str(uuid.uuid4()),
            "snapshot_type": snapshot_type,
            "raw_input": raw_input,
            "memory_excerpt": memory_excerpt,  # Legacy session log memory
            "user_preferences": user_preferences_formatted,  # All user preferences
            "long_term_memory": long_term_formatted,  # Top 5 relevant facts
            "short_term_memory": short_term_formatted,  # Last 3 conversations
            "prev_objective": "",
            "prev_confidence": None,
            "timestamp": datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z",
            "schema_version": 1,
            "current_plan": current_plan or "Initial Query Mode, plan not created"
        }
    
    def run(self, perception_input: dict) -> dict:
        """Run perception on given input using the specified prompt file."""
        prompt_template = Path(self.perception_prompt_path).read_text(encoding="utf-8")
        full_prompt = f"{prompt_template.strip()}\n\n```json\n{json.dumps(perception_input, indent=2)}\n```"

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": full_prompt}
                ],
                temperature=0.7
            )
        except Exception as e:
            print(f"🚫 Perception LLM ServerError: {e}")
            return {
                "step_index": 0,
                "description": "Perception model unavailable: server overload.",
                "type": "NOP",
                "code": "",
                "conclusion": "",
                "plan_text": ["Step 0: Perception model returned a 503. Exiting to avoid loop."],
                "raw_text": str(e)
            }

        raw_text = response.choices[0].message.content.strip()

        try:
            json_block = raw_text.split("```json")[1].split("```")[0].strip()

            # Minimal sanitization — no unicode decoding
            output = json.loads(json_block)

            # ✅ Patch missing fields for PerceptionSnapshot
            required_fields = {
                "entities": [],
                "result_requirement": "No requirement specified.",
                "original_goal_achieved": False,
                "reasoning": "No reasoning given.",
                "local_goal_achieved": False,
                "local_reasoning": "No local reasoning given.",
                "last_tooluse_summary": "None",
                "solution_summary": "No summary.",
                "confidence": "0.0"
            }

            for key, default in required_fields.items():
                output.setdefault(key, default)

            return output

        except Exception as e:
            # Optional: log to disk for inspection
            import pdb; pdb.set_trace()

            print("❌ EXCEPTION IN PERCEPTION:", e)
            return {
                "entities": [],
                "result_requirement": "N/A",
                "original_goal_achieved": False,
                "reasoning": "Perception failed to parse model output as JSON.",
                "local_goal_achieved": False,
                "local_reasoning": "Could not extract structured information.",
                "solution_summary": "Not ready yet",
                "confidence": "0.0"
            }


