"""
Migration script to convert existing JSON conversation logs to FAISS vector store format.
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from memory.conversation_vector_store import ConversationVectorStore
from memory.summarizer import SummarizationAgent


def extract_conversation_turns(json_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Extract conversation turns (query-response pairs) from JSON conversation log.
    
    Args:
        json_data: JSON conversation log data
    
    Returns:
        List of turn dictionaries with query and response
    """
    turns = []
    messages = json_data.get("messages", [])
    
    # Group messages by turn_number
    turns_dict = {}
    for msg in messages:
        turn_num = msg.get("turn_number", 0)
        role = msg.get("role", "")
        content = msg.get("content", "")
        
        if turn_num not in turns_dict:
            turns_dict[turn_num] = {"user": None, "assistant": None}
        
        if role == "user":
            turns_dict[turn_num]["user"] = content
        elif role == "assistant":
            turns_dict[turn_num]["assistant"] = content
    
    # Create turn pairs
    for turn_num, turn_data in sorted(turns_dict.items()):
        user_query = turn_data["user"]
        agent_response = turn_data["assistant"]
        
        # Only include turns that have both query and response
        if user_query and agent_response:
            turns.append({
                "turn_number": turn_num,
                "user_query": user_query,
                "agent_response": agent_response
            })
        elif user_query:
            # If only query exists, use empty response
            turns.append({
                "turn_number": turn_num,
                "user_query": user_query,
                "agent_response": ""
            })
    
    return turns


def migrate_conversation_logs(
    base_dir: str = "memory/conversation_logs",
    dry_run: bool = False
):
    """
    Migrate all JSON conversation logs to FAISS vector store format.
    
    Args:
        base_dir: Base directory for conversation logs
        dry_run: If True, only show what would be migrated without actually doing it
    """
    base_path = Path(base_dir)
    if not base_path.exists():
        print(f"❌ Directory {base_dir} does not exist")
        return
    
    # Initialize components
    summarizer = SummarizationAgent()
    vector_store = ConversationVectorStore()
    
    migrated_count = 0
    skipped_count = 0
    error_count = 0
    
    print("🚀 Starting conversation logs migration to FAISS vector store...\n")
    
    # Find all JSON files in the conversation_logs directory
    json_files = list(base_path.rglob("*.json"))
    
    if not json_files:
        print("ℹ️  No JSON conversation log files found")
        return
    
    print(f"📁 Found {len(json_files)} JSON file(s) to migrate\n")
    
    for json_file in json_files:
        try:
            # Skip if already in vector store format (has index.bin in same directory)
            session_dir = json_file.parent
            if (session_dir / "index.bin").exists():
                print(f"⏭️  Skipping (already migrated): {json_file}")
                skipped_count += 1
                continue
            
            # Read JSON file
            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            user_id = data.get("user_id", "")
            session_id = data.get("session_id", "")
            
            if not user_id or not session_id:
                print(f"⚠️  Skipping {json_file.name}: missing user_id or session_id")
                skipped_count += 1
                continue
            
            # Extract conversation turns
            turns = extract_conversation_turns(data)
            
            if not turns:
                print(f"⏭️  Skipping {json_file.name}: no valid conversation turns found")
                skipped_count += 1
                continue
            
            # Extract date from path: conversation_logs/YYYY/MM/DD/...
            parts = json_file.parts
            try:
                conv_logs_idx = parts.index("conversation_logs")
                date_parts = parts[conv_logs_idx + 1:conv_logs_idx + 4]
                
                if len(date_parts) >= 3:
                    year = int(date_parts[0])
                    month = int(date_parts[1])
                    day = int(date_parts[2])
                else:
                    # Fallback to current date
                    now = datetime.now()
                    year, month, day = now.year, now.month, now.day
            except (ValueError, IndexError):
                # Fallback to current date
                now = datetime.now()
                year, month, day = now.year, now.month, now.day
            
            print(f"📝 Processing: {json_file.name}")
            print(f"   User ID: {user_id}")
            print(f"   Session ID: {session_id}")
            print(f"   Date: {year}/{month:02d}/{day:02d}")
            print(f"   Turns: {len(turns)}")
            
            if dry_run:
                print(f"   [DRY RUN] Would migrate {len(turns)} turns")
                migrated_count += len(turns)
                continue
            
            # Migrate each turn
            for turn in turns:
                try:
                    # Summarize query and response
                    summaries = summarizer.summarize_pair(
                        user_query=turn["user_query"],
                        agent_response=turn["agent_response"],
                        memory_type=None
                    )
                    
                    # Store in vector store
                    vector_store.add_conversation_turn(
                        user_id=user_id,
                        session_id=session_id,
                        turn_number=turn["turn_number"],
                        query_summary=summaries["query_summary"],
                        response_summary=summaries["response_summary"],
                        year=year,
                        month=month,
                        day=day
                    )
                    
                    migrated_count += 1
                except Exception as e:
                    print(f"   ⚠️  Error migrating turn {turn['turn_number']}: {e}")
                    error_count += 1
            
            print(f"   ✅ Migrated {len(turns)} turn(s)")
            
            # Optionally backup or remove old JSON file
            # For now, we'll keep it but could be removed later
            # json_file.rename(json_file.with_suffix('.json.backup'))
            
        except Exception as e:
            print(f"❌ Error processing {json_file}: {e}")
            error_count += 1
    
    print(f"\n📊 Migration Summary:")
    print(f"   ✅ Migrated: {migrated_count} conversation turn(s)")
    print(f"   ⏭️  Skipped: {skipped_count} file(s)")
    print(f"   ❌ Errors: {error_count} file(s)")
    
    if dry_run:
        print(f"\n⚠️  This was a DRY RUN. No actual changes were made.")
        print(f"   Run without --dry-run to perform the migration.")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Migrate conversation logs to FAISS vector store")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be migrated without actually doing it"
    )
    parser.add_argument(
        "--base-dir",
        default="memory/conversation_logs",
        help="Base directory for conversation logs (default: memory/conversation_logs)"
    )
    
    args = parser.parse_args()
    
    migrate_conversation_logs(
        base_dir=args.base_dir,
        dry_run=args.dry_run
    )

