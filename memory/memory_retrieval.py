"""
Memory retrieval functions for accessing stored memories.
"""

import json
from pathlib import Path
from typing import List, Dict, Optional, Any
import faiss
import numpy as np
import requests

from memory.conversation_vector_store import ConversationVectorStore


class MemoryRetrieval:
    """
    Retrieve memories from different storage systems.
    Now uses conversation vector store for long-term and short-term memory.
    """
    
    def __init__(self):
        # Removed long_term_path and short_term_path - now using conversation_logs vector store
        self.preferences_path = Path("memory/user_preferences")
        # Note: preferences stored as: user_preferences/<user_id>/preferences.json
        
        # Embedding configuration
        self.embed_url = "http://localhost:11434/api/embeddings"
        self.embed_model = "nomic-embed-text"
        
        # Initialize conversation vector store (handles both long-term and short-term memory)
        self.conversation_store = ConversationVectorStore(
            embed_url=self.embed_url,
            embed_model=self.embed_model
        )
    
    def get_embedding(self, text: str) -> np.ndarray:
        """Get embedding for text."""
        try:
            result = requests.post(
                self.embed_url,
                json={"model": self.embed_model, "prompt": text},
                timeout=10
            )
            result.raise_for_status()
            return np.array(result.json()["embedding"], dtype=np.float32)
        except Exception as e:
            print(f"⚠️ Embedding failed: {e}")
            return np.zeros(768, dtype=np.float32)
    
    def retrieve_long_term_memory(
        self,
        query: str,
        user_id: str,
        session_id: str,
        top_k: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Retrieve from long-term memory using conversation vector store.
        Searches ONLY within the specific user_id and session_id's vector DB.
        Uses semantic search to find top K relevant conversations within that session.
        
        Args:
            query: Search query
            user_id: User identifier (required) - determines which user's vector DB
            session_id: Session identifier (required) - determines which specific session's vector DB
            top_k: Number of results to return (default: 3)
        
        Returns:
            List of conversation entries with query_summary and response_summary
        """
        if not user_id or not session_id:
            return []
        
        try:
            # Search ONLY within the specific session_id's vector DB
            # Path: conversation_logs/YYYY/MM/DD/<user_id>/<session_id>/index.bin
            results = self.conversation_store.search_conversations(
                query=query,
                user_id=user_id,
                session_id=session_id,
                top_k=top_k,
                search_all_sessions=False  # Search ONLY within the specified session_id
            )
            
            # Format results for perception prompt
            formatted_results = []
            for entry in results:
                formatted_results.append({
                    "query_summary": entry.get("query_summary", ""),
                    "response_summary": entry.get("response_summary", ""),
                    "turn_number": entry.get("turn_number", 0),
                    "session_id": entry.get("session_id", ""),
                    "timestamp": entry.get("timestamp", "")
                })
            
            return formatted_results
            
        except Exception as e:
            print(f"⚠️ Long-term memory retrieval failed: {e}")
            return []
    
    def retrieve_short_term_buffer(
        self,
        user_id: str,
        session_id: str,
        limit: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Retrieve from short-term buffer memory using conversation vector store.
        Gets the last N conversation turns from the current session.
        
        Args:
            user_id: User identifier
            session_id: Session identifier
            limit: Maximum number of recent entries (default: 3)
        
        Returns:
            List of recent conversation entries with query_summary and response_summary
        """
        if not user_id or not session_id:
            return []
        
        try:
            # Get last N conversations from the current session
            results = self.conversation_store.get_last_conversations(
                user_id=user_id,
                session_id=session_id,
                limit=limit
            )
            
            # Format results for perception prompt
            formatted_results = []
            for entry in results:
                formatted_results.append({
                    "query_summary": entry.get("query_summary", ""),
                    "response_summary": entry.get("response_summary", ""),
                    "turn_number": entry.get("turn_number", 0),
                    "timestamp": entry.get("timestamp", "")
                })
            
            return formatted_results
            
        except Exception as e:
            print(f"⚠️ Short-term buffer retrieval failed: {e}")
            return []
    
    def retrieve_user_preferences(
        self,
        user_id: str
    ) -> List[Dict[str, Any]]:
        """
        Retrieve user preferences.
        Reads from: memory/user_preferences/<user_id>/preferences.json
        
        Args:
            user_id: User identifier
        
        Returns:
            List of user preferences
        """
        pref_file = self.preferences_path / user_id / "preferences.json"
        
        if not pref_file.exists():
            return []
        
        try:
            with open(pref_file, "r", encoding="utf-8") as f:
                pref_data = json.load(f)
            
            preferences = pref_data.get("preferences", [])
            return preferences
        except Exception as e:
            print(f"⚠️ Error reading preferences from {pref_file}: {e}")
            return []

