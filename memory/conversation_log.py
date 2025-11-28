import json
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Any

from memory.conversation_vector_store import ConversationVectorStore


def get_conversation_store_path(session_id: str, user_id: str, base_dir: str = "memory/conversation_logs", create_dirs: bool = True) -> Path:
    """
    Construct the full path to the conversation vector store directory.
    Format: memory/conversation_logs/YYYY/MM/DD/<user_id>/<session_id>/
    
    Args:
        session_id: Session identifier
        user_id: User identifier
        base_dir: Base directory for conversation logs
        create_dirs: If True, create the directory structure (default: True for writing)
    """
    now = datetime.now()
    day_dir = Path(base_dir) / str(now.year) / f"{now.month:02d}" / f"{now.day:02d}" / user_id / session_id
    if create_dirs:
        day_dir.mkdir(parents=True, exist_ok=True)
    return day_dir


def log_user_message(
    user_id: str,
    session_id: str,
    turn_number: int,
    user_message: str,
    base_dir: str = "memory/conversation_logs"
) -> None:
    """
    Log a user message to the conversation log.
    Note: Messages are now stored in the vector store via MemoryWriter.
    This function is kept for backward compatibility but does minimal logging.
    """
    # Conversation logs are now handled by ConversationVectorStore via MemoryWriter
    # This function is kept for compatibility but doesn't store in JSON anymore
    print(f"💬 User message logged (turn {turn_number})")


def log_agent_message(
    user_id: str,
    session_id: str,
    turn_number: int,
    agent_message: str,
    base_dir: str = "memory/conversation_logs",
    metadata: Optional[Dict[str, Any]] = None
) -> None:
    """
    Log an agent message to the conversation log.
    Note: Messages are now stored in the vector store via MemoryWriter.
    This function is kept for backward compatibility but does minimal logging.
    """
    # Conversation logs are now handled by ConversationVectorStore via MemoryWriter
    # This function is kept for compatibility but doesn't store in JSON anymore
    print(f"🤖 Agent message logged (turn {turn_number})")


def get_conversation_turn_number(session_id: str, user_id: str, base_dir: str = "memory/conversation_logs") -> int:
    """
    Get the next turn number for a session by counting existing entries in vector store.
    Returns 1 if no conversation exists yet.
    """
    from memory.conversation_vector_store import ConversationVectorStore
    
    store = ConversationVectorStore()
    # Don't create directories when reading - only check if they exist
    store_dir = get_conversation_store_path(session_id, user_id, base_dir, create_dirs=False)
    metadata_file = store_dir / "metadata.json"
    
    if not metadata_file.exists():
        return 1
    
    try:
        with open(metadata_file, "r", encoding="utf-8") as f:
            metadata = json.load(f)
        
        if not metadata:
            return 1
        
        # Get max turn number
        turn_numbers = [entry.get("turn_number", 0) for entry in metadata]
        if not turn_numbers:
            return 1
        
        return max(turn_numbers) + 1
            
    except (json.JSONDecodeError, FileNotFoundError, KeyError):
        return 1

