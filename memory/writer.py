import os
import json
from dotenv import load_dotenv
from openai import OpenAI
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path
import hashlib

load_dotenv(override=True)  # Override system env vars with .env file

from memory.summarizer import SummarizationAgent
from memory.conversation_vector_store import ConversationVectorStore


class MemoryWriter:
    """
    Memory writer agent that stores classified memories in appropriate storage systems.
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
        
        # Embedding configuration (for conversation_vector_store)
        self.embed_url = "http://localhost:11434/api/embeddings"
        self.embed_model = "nomic-embed-text"
        
        # Storage paths (user_preferences only - long_term and short_term_buffer are now handled by conversation_logs vector store)
        self.preferences_path = Path("memory/user_preferences")
        
        # Initialize base directories (only user_preferences)
        self.preferences_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize summarizer and conversation vector store
        self.summarizer = SummarizationAgent(api_key=api_key, model=model)
        self.conversation_store = ConversationVectorStore(embed_url=self.embed_url, embed_model=self.embed_model)
    
    def write_memory(
        self,
        classification: Dict[str, Any],
        user_id: str,
        session_id: Optional[str] = None,
        turn_number: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Write memory based on classification.
        
        Args:
            classification: Classification result from MemoryTypeClassifier
            user_id: User identifier
            session_id: Optional session identifier
            turn_number: Optional turn number
        
        Returns:
            Dictionary with write results
        """
        
        memory_type = classification.get("memory_type", "not_useful")
        user_input = classification.get("user_input", "")
        agent_output = classification.get("agent_output", "")
        
        result = {
            "memory_type": memory_type,
            "written": False,
            "storage_locations": []
        }
        
        # Only store useful memories (user_preference, factual_info) in conversation logs
        # not_useful memories are not stored in conversation_logs
        if memory_type == "not_useful":
            result["written"] = True
            result["reason"] = "Not stored - classified as not_useful"
            return result
        
        # For useful memories, store in conversation logs (vector store) with query and response summaries
        summaries = self.summarizer.summarize_pair(
            user_query=user_input,
            agent_response=agent_output,
            memory_type=memory_type
        )
        query_summary = summaries["query_summary"]
        response_summary = summaries["response_summary"]
        
        # Store in conversation vector store
        conv_entry_id = self.conversation_store.add_conversation_turn(
            user_id=user_id,
            session_id=session_id or "unknown",
            turn_number=turn_number or 0,
            query_summary=query_summary,
            response_summary=response_summary
        )
        result["conversation_entry_id"] = conv_entry_id
        result["storage_locations"].append("conversation_logs")
        
        # For other memory types, also store in specialized stores
        if memory_type == "factual_info":
            # All memories (including factual_info) are now stored in conversation_logs vector store
            # The conversation_logs vector store handles both long-term and short-term memory
            # No need for separate long_term and short_term_buffer folders
            result["written"] = True
            result["storage_locations"] = ["conversation_logs"]  # Already stored above
        
        elif memory_type == "user_preference":
            # For user preferences, only store the user's preference (query_summary), not the agent's response
            # Summarize only the user's preference statement
            user_preference_summary = self._summarize_user_preference(query_summary)
            
            # Write to user preferences (JSON)
            pref_id = self._write_to_user_preferences(
                user_preference_summary, user_id, session_id, turn_number
            )
            
            result["written"] = True
            result["storage_locations"].append("user_preferences")  # Append, don't overwrite (already has conversation_logs)
            result["preference_id"] = pref_id
        
        return result
    
    def _summarize(self, text: str, memory_type: str) -> str:
        """Summarize text using LLM before storing."""
        
        prompt = f"""You are summarizing information for memory storage. Create a concise, factual summary that preserves key information.

Memory Type: {memory_type}

Original Text:
{text}

Create a summary that:
- Preserves all important facts and details
- Is concise but complete
- Can be used as context in future conversations
- Maintains clarity and accuracy

Return ONLY the summary text, no additional explanation or formatting."""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7
            )
            summary = response.choices[0].message.content.strip()
            return summary
        except Exception as e:
            print(f"⚠️ Summarization failed: {e}")
            # Fallback: return truncated original
            return text[:500] + "..." if len(text) > 500 else text
    
    def _summarize_user_preference(self, query_summary: str) -> str:
        """Extract and summarize ONLY the user's preference information, excluding conversational elements."""
        
        prompt = f"""You are extracting user preference information for memory storage. Extract ONLY the core preference facts from the user's statement, removing all conversational elements.

User's Statement Summary:
{query_summary}

Extract ONLY:
- Profession/Job title (e.g., "data scientist", "software engineer")
- Interests/Hobbies (e.g., "loves working with data", "enjoys reading")
- Likes/Preferences (e.g., "loves eating ice cream", "prefers dark mode")
- Personal characteristics relevant to preferences

EXCLUDE:
- Conversational elements (greetings, confirmations, gratitude, acknowledgments)
- Agent interactions or responses
- Contextual information that isn't a preference
- Phrases like "who confirms", "expresses gratitude", "who says", etc.

Examples:
Input: "User Karthick is a data scientist who confirms his identity and expresses gratitude."
Output: "User is a data scientist"

Input: "User is a data scientist who loves working with data and enjoys eating ice cream."
Output: "User is a data scientist who loves working with data and enjoys eating ice cream"

Input: "User prefers dark mode and Python programming language, and thanks the agent."
Output: "User prefers dark mode and Python programming language"

Return ONLY the extracted preference information, no conversational elements or additional text."""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3  # Lower temperature for more consistent extraction
            )
            summary = response.choices[0].message.content.strip()
            return summary
        except Exception as e:
            print(f"⚠️ User preference summarization failed: {e}")
            # Fallback: return the query summary as-is
            return query_summary
    
    # Removed _get_embedding(), _write_to_long_term(), and _write_to_short_term_buffer()
    # All memories are now stored in conversation_logs vector store
    # Embedding and vector operations are handled by conversation_vector_store
    # Long-term and short-term memory retrieval is handled by conversation_vector_store
    
    def _write_to_user_preferences(
        self,
        summarized_text: str,
        user_id: str,
        session_id: Optional[str],
        turn_number: Optional[int]
    ) -> str:
        """Write to user preferences memory (JSON).
        Format: memory/user_preferences/<user_id>/preferences.json
        """
        user_pref_dir = self.preferences_path / user_id
        user_pref_dir.mkdir(parents=True, exist_ok=True)
        pref_file = user_pref_dir / "preferences.json"
        
        # Load existing preferences or create new
        if pref_file.exists():
            try:
                with open(pref_file, "r", encoding="utf-8") as f:
                    pref_data = json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                pref_data = {"user_id": user_id, "preferences": []}
        else:
            pref_data = {"user_id": user_id, "preferences": []}
        
        # Generate preference ID
        pref_id = hashlib.md5(
            f"{user_id}_{session_id}_{turn_number}_{summarized_text}".encode()
        ).hexdigest()[:16]
        
        # Add preference
        preference = {
            "preference_id": pref_id,
            "session_id": session_id,
            "turn_number": turn_number,
            "text": summarized_text,
            "created_at": datetime.utcnow().isoformat() + "Z"
        }
        
        pref_data["preferences"].append(preference)
        
        # Save
        pref_file.write_text(json.dumps(pref_data, indent=2))
        
        print(f"✅ Written to user preferences: {pref_id}")
        return pref_id

