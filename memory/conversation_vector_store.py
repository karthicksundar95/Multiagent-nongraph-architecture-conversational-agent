"""
Conversation Vector Store - FAISS-based storage for conversation summaries.
Stores query and response summaries as vectors for semantic search.
"""

import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
import faiss
import numpy as np
import requests


class ConversationVectorStore:
    """
    Manages FAISS vector store for conversation logs.
    Each session has its own vector store at: conversation_logs/YYYY/MM/DD/<user_id>/<session_id>/
    """
    
    def __init__(self, embed_url: str = "http://localhost:11434/api/embeddings", embed_model: str = "nomic-embed-text"):
        self.embed_url = embed_url
        self.embed_model = embed_model
        self.base_dir = Path("memory/conversation_logs")
        self.embedding_dim = 768  # Default for nomic-embed-text
    
    def _get_embedding(self, text: str) -> np.ndarray:
        """Get embedding for text."""
        try:
            result = requests.post(
                self.embed_url,
                json={"model": self.embed_model, "prompt": text},
                timeout=10
            )
            result.raise_for_status()
            embedding = np.array(result.json()["embedding"], dtype=np.float32)
            self.embedding_dim = len(embedding)  # Update dimension if different
            return embedding
        except Exception as e:
            print(f"⚠️ Embedding failed: {e}")
            # Return zero vector as fallback
            return np.zeros(self.embedding_dim, dtype=np.float32)
    
    def _get_store_path(self, user_id: str, session_id: str, year: Optional[int] = None, month: Optional[int] = None, day: Optional[int] = None, create_dirs: bool = False) -> Path:
        """
        Get the path to the vector store directory for a session.
        Format: conversation_logs/YYYY/MM/DD/<user_id>/<session_id>/
        
        Args:
            user_id: REQUIRED - User identifier (UUID from email)
            session_id: REQUIRED - Session identifier
            year, month, day: Optional date (defaults to today)
            create_dirs: If True, create the directory structure (default: False)
        
        Returns:
            Path to the vector store directory
        """
        if not user_id:
            raise ValueError("user_id is required for conversation vector store path")
        if not session_id:
            raise ValueError("session_id is required for conversation vector store path")
        
        if year is None or month is None or day is None:
            now = datetime.now()
            year, month, day = now.year, now.month, now.day
        
        # Always include user_id in path: YYYY/MM/DD/<user_id>/<session_id>/
        store_dir = self.base_dir / str(year) / f"{month:02d}" / f"{day:02d}" / user_id / session_id
        
        # Only create directories when explicitly requested (for writing)
        if create_dirs:
            store_dir.mkdir(parents=True, exist_ok=True)
        
        return store_dir
    
    def add_conversation_turn(
        self,
        user_id: str,
        session_id: str,
        turn_number: int,
        query_summary: str,
        response_summary: str,
        year: Optional[int] = None,
        month: Optional[int] = None,
        day: Optional[int] = None
    ) -> str:
        """
        Add a conversation turn (query and response summaries) to the vector store.
        
        Args:
            user_id: User identifier
            session_id: Session identifier
            turn_number: Turn number in the session
            query_summary: Summarized user query
            response_summary: Summarized agent response
            year, month, day: Optional date (defaults to today)
        
        Returns:
            Entry ID
        """
        store_dir = self._get_store_path(user_id, session_id, year, month, day, create_dirs=True)
        index_file = store_dir / "index.bin"
        metadata_file = store_dir / "metadata.json"
        
        # Combine query and response for embedding
        combined_text = f"Query: {query_summary}\nResponse: {response_summary}"
        embedding = self._get_embedding(combined_text)
        
        # Load or create index
        if index_file.exists() and metadata_file.exists():
            try:
                index = faiss.read_index(str(index_file))
                metadata = json.loads(metadata_file.read_text())
            except Exception as e:
                print(f"⚠️ Error loading existing index: {e}, creating new one")
                index = faiss.IndexFlatL2(len(embedding))
                metadata = []
        else:
            index = faiss.IndexFlatL2(len(embedding))
            metadata = []
        
        # Add to index
        index.add(embedding.reshape(1, -1))
        
        # Create entry
        entry_id = f"{user_id}_{session_id}_{turn_number}_{datetime.utcnow().timestamp()}"
        entry = {
            "entry_id": entry_id,
            "user_id": user_id,
            "session_id": session_id,
            "turn_number": turn_number,
            "query_summary": query_summary,
            "response_summary": response_summary,
            "combined_text": combined_text,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
        metadata.append(entry)
        
        # Save
        faiss.write_index(index, str(index_file))
        metadata_file.write_text(json.dumps(metadata, indent=2))
        
        return entry_id
    
    def search_conversations(
        self,
        query: str,
        user_id: str,
        session_id: Optional[str] = None,
        top_k: int = 3,
        search_all_sessions: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Search for relevant conversations using semantic search.
        
        How it determines which vector DBs to query:
        1. user_id: Required - identifies which user's conversations to search
        2. session_id: Optional - if provided and search_all_sessions=False, searches only that session
        3. If search_all_sessions=True: Searches ALL sessions for the user_id across all dates
        
        Path structure: conversation_logs/YYYY/MM/DD/<user_id>/<session_id>/index.bin
        
        Args:
            query: Search query
            user_id: User identifier (UUID from email) - REQUIRED to know which user's data to search
            session_id: Optional session ID - if None, searches all sessions for the user
            top_k: Number of results to return
            search_all_sessions: If True, search across all sessions for the user (long-term memory)
                                 If False, search only in the specified session_id
        
        Returns:
            List of conversation entries sorted by relevance
        """
        if not user_id:
            print("⚠️  user_id is required to search conversation logs")
            return []
        
        query_embedding = self._get_embedding(query).reshape(1, -1)
        results = []
        searched_sessions = []
        
        # Determine which sessions to search
        if session_id and not search_all_sessions:
            # Search only in specific session for this user (don't create dirs when searching)
            store_dir = self._get_store_path(user_id, session_id, create_dirs=False)
            if store_dir.exists() and (store_dir / "index.bin").exists():
                # Verify metadata before searching
                metadata_file = store_dir / "metadata.json"
                if self._verify_vector_db_identity(metadata_file, user_id, session_id):
                    self._search_in_session(store_dir, query_embedding, top_k, results, user_id, session_id)
                    searched_sessions.append(str(store_dir))
                else:
                    print(f"⚠️ Vector DB identity verification failed for {store_dir}")
        else:
            # Search across all sessions for this user_id
            # Find all user_id directories across all dates: conversation_logs/YYYY/MM/DD/<user_id>/
            user_dirs_found = []
            for year_dir in self.base_dir.glob("*"):
                if not year_dir.is_dir() or not year_dir.name.isdigit():
                    continue
                for month_dir in year_dir.glob("*"):
                    if not month_dir.is_dir():
                        continue
                    for day_dir in month_dir.glob("*"):
                        if not day_dir.is_dir():
                            continue
                        user_dir = day_dir / user_id
                        if user_dir.exists() and user_dir.is_dir():
                            user_dirs_found.append(user_dir)
            
            if not user_dirs_found:
                print(f"ℹ️  No conversation logs found for user_id: {user_id}")
                return []
            
            # Search all sessions in found user directories
            for user_dir in user_dirs_found:
                for session_dir in user_dir.iterdir():
                    if session_dir.is_dir() and (session_dir / "index.bin").exists():
                        # If session_id specified, only search that session
                        if session_id and session_dir.name != session_id:
                            continue
                        
                        # Verify metadata before searching
                        metadata_file = session_dir / "metadata.json"
                        if self._verify_vector_db_identity(metadata_file, user_id, session_id):
                            self._search_in_session(session_dir, query_embedding, top_k, results, user_id, session_id)
                            searched_sessions.append(str(session_dir))
                        else:
                            print(f"⚠️ Skipping vector DB (identity mismatch): {session_dir}")
        
        # Log which vector DBs were searched (for debugging)
        if searched_sessions:
            print(f"🔍 Searched {len(searched_sessions)} vector DB(s) for user_id={user_id}, session_id={session_id or 'all'}")
        
        # Sort by distance (lower is better) and return top_k
        results.sort(key=lambda x: x["distance"])
        return results[:top_k]
    
    def _verify_vector_db_identity(
        self,
        metadata_file: Path,
        expected_user_id: str,
        expected_session_id: Optional[str] = None
    ) -> bool:
        """
        Verify that a vector DB's metadata matches the expected user_id and session_id.
        
        Args:
            metadata_file: Path to metadata.json
            expected_user_id: Expected user_id
            expected_session_id: Optional expected session_id
        
        Returns:
            True if metadata matches, False otherwise
        """
        if not metadata_file.exists():
            return False
        
        try:
            metadata = json.loads(metadata_file.read_text())
            if not metadata or len(metadata) == 0:
                return False
            
            # Check first entry (all entries should have same user_id and session_id)
            first_entry = metadata[0]
            metadata_user_id = first_entry.get("user_id", "")
            metadata_session_id = first_entry.get("session_id", "")
            
            # Verify user_id matches
            if metadata_user_id != expected_user_id:
                return False
            
            # If session_id specified, verify it matches
            if expected_session_id and metadata_session_id != expected_session_id:
                return False
            
            return True
        except Exception as e:
            print(f"⚠️ Error verifying vector DB identity: {e}")
            return False
    
    def _search_in_session(
        self,
        session_dir: Path,
        query_embedding: np.ndarray,
        top_k: int,
        results: List[Dict[str, Any]],
        expected_user_id: str,
        expected_session_id: Optional[str] = None
    ):
        """
        Search within a specific session directory.
        Verifies metadata to ensure correct vector DB identity.
        """
        index_file = session_dir / "index.bin"
        metadata_file = session_dir / "metadata.json"
        
        if not (index_file.exists() and metadata_file.exists()):
            return
        
        # Verify this is the correct vector DB by checking metadata
        if not self._verify_vector_db_identity(metadata_file, expected_user_id, expected_session_id):
            print(f"⚠️ Vector DB identity mismatch: {session_dir}")
            return
        
        try:
            index = faiss.read_index(str(index_file))
            metadata = json.loads(metadata_file.read_text())
            
            if len(metadata) == 0:
                return
            
            # Search
            k = min(top_k, len(metadata))
            D, I = index.search(query_embedding, k=k)
            
            # Add results
            for idx, distance in zip(I[0], D[0]):
                if idx < len(metadata):
                    entry = metadata[idx].copy()
                    entry["distance"] = float(distance)
                    entry["session_dir"] = str(session_dir)
                    results.append(entry)
        except Exception as e:
            print(f"⚠️ Error searching session {session_dir}: {e}")
    
    def get_last_conversations(
        self,
        user_id: str,
        session_id: str,
        limit: int = 3,
        year: Optional[int] = None,
        month: Optional[int] = None,
        day: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get the last N conversation turns from a specific session.
        
        How it determines which vector DB to query:
        1. user_id: Required - identifies which user's session
        2. session_id: Required - identifies which specific session
        3. Path: conversation_logs/YYYY/MM/DD/<user_id>/<session_id>/metadata.json
        
        Args:
            user_id: User identifier (UUID from email) - REQUIRED
            session_id: Session identifier - REQUIRED to know which session's vector DB to query
            limit: Number of recent conversations to return
            year, month, day: Optional date (defaults to today, but will search backwards if not found)
        
        Returns:
            List of conversation entries (most recent first)
        """
        if not user_id or not session_id:
            print("⚠️  user_id and session_id are required to get last conversations")
            return []
        
        # Try current date first, then search backwards if not found
        if year and month and day:
            dates_to_try = [(year, month, day)]
        else:
            # Try today and last 7 days
            now = datetime.now()
            dates_to_try = [(now.year, now.month, now.day)]
            for i in range(1, 8):
                check_date = datetime(now.year, now.month, now.day) - timedelta(days=i)
                dates_to_try.append((check_date.year, check_date.month, check_date.day))
        
        for year, month, day in dates_to_try:
            # Don't create directories when searching - only check if they exist
            store_dir = self._get_store_path(user_id, session_id, year, month, day, create_dirs=False)
            metadata_file = store_dir / "metadata.json"
            
            if metadata_file.exists():
                # Verify this is the correct vector DB by checking metadata
                if not self._verify_vector_db_identity(metadata_file, user_id, session_id):
                    print(f"⚠️ Vector DB identity mismatch: {store_dir}")
                    continue
                
                try:
                    metadata = json.loads(metadata_file.read_text())
                    # Sort by turn_number descending, then by timestamp descending
                    sorted_metadata = sorted(
                        metadata,
                        key=lambda x: (x.get("turn_number", 0), x.get("timestamp", "")),
                        reverse=True
                    )
                    print(f"📂 Retrieved from: {store_dir} (verified: user_id={user_id}, session_id={session_id})")
                    return sorted_metadata[:limit]
                except Exception as e:
                    print(f"⚠️ Error reading last conversations from {metadata_file}: {e}")
                    continue
        
        print(f"ℹ️  No conversation logs found for user_id={user_id}, session_id={session_id}")
        return []

