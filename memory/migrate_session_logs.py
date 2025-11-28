"""
Migration script to reorganize session_logs from old structure to new structure.
Old: memory/session_logs/YYYY/MM/DD/<session_id>.json
New: memory/session_logs/YYYY/MM/DD/<user_id>/<session_id>.json
"""

import json
import shutil
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from agent.user_identifier import email_to_user_id

def migrate_session_logs(email: str = "karthicksundar1510@gmail.com"):
    """
    Migrate existing session_logs to new folder structure with user_id.
    
    Args:
        email: Email address to use for generating user_id for existing data
    """
    user_id = email_to_user_id(email)
    print(f"📧 Email: {email}")
    print(f"🆔 User ID: {user_id}\n")
    
    old_base = Path("memory/session_logs")
    migrated_count = 0
    error_count = 0
    
    # Find all JSON files in old structure
    for json_file in old_base.rglob("*.json"):
        # Skip if already in new structure (has user_id folder)
        if json_file.parent.name == user_id:
            print(f"⏭️  Skipping (already migrated): {json_file}")
            continue
        
        # Check if it's a date folder structure (YYYY/MM/DD)
        parts = json_file.parts
        try:
            # Find session_logs in path
            session_logs_idx = parts.index("session_logs")
            date_parts = parts[session_logs_idx + 1:]
            
            # Should be: YYYY/MM/DD/filename.json
            if len(date_parts) == 4:
                year, month, day, filename = date_parts
                
                # Validate date structure
                if year.isdigit() and month.isdigit() and day.isdigit():
                    # Create new path with user_id
                    new_dir = old_base / year / month / day / user_id
                    new_dir.mkdir(parents=True, exist_ok=True)
                    new_path = new_dir / filename
                    
                    # Read and update user_id in JSON if needed
                    try:
                        with open(json_file, "r", encoding="utf-8") as f:
                            data = json.load(f)
                        
                        # Update user_id in data
                        if isinstance(data, dict):
                            data["user_id"] = user_id
                            # Also update in state_snapshot if exists
                            if "state_snapshot" in data:
                                data["state_snapshot"]["user_id"] = user_id
                        
                        # Write to new location
                        with open(new_path, "w", encoding="utf-8") as f:
                            json.dump(data, f, indent=2)
                        
                        # Remove old file
                        json_file.unlink()
                        
                        print(f"✅ Migrated: {json_file.name} → {new_path}")
                        migrated_count += 1
                    except Exception as e:
                        print(f"❌ Error migrating {json_file}: {e}")
                        error_count += 1
        except (ValueError, IndexError):
            # Not in expected structure, skip
            continue
    
    print(f"\n📊 Migration Summary:")
    print(f"   ✅ Migrated: {migrated_count} files")
    print(f"   ❌ Errors: {error_count} files")
    
    # Also migrate conversation_logs if they exist
    print(f"\n🔄 Migrating conversation_logs...")
    migrate_conversation_logs(email, user_id)


def migrate_conversation_logs(email: str, user_id: str):
    """Migrate conversation_logs to new structure."""
    old_base = Path("memory/conversation_logs")
    if not old_base.exists():
        print("   ℹ️  No conversation_logs directory found")
        return
    
    migrated_count = 0
    error_count = 0
    
    for json_file in old_base.rglob("*.json"):
        # Skip if already in new structure
        if json_file.parent.name == user_id:
            print(f"   ⏭️  Skipping (already migrated): {json_file}")
            continue
        
        parts = json_file.parts
        try:
            conv_logs_idx = parts.index("conversation_logs")
            date_parts = parts[conv_logs_idx + 1:]
            
            if len(date_parts) == 4:
                year, month, day, filename = date_parts
                
                if year.isdigit() and month.isdigit() and day.isdigit():
                    new_dir = old_base / year / month / day / user_id
                    new_dir.mkdir(parents=True, exist_ok=True)
                    new_path = new_dir / filename
                    
                    try:
                        with open(json_file, "r", encoding="utf-8") as f:
                            data = json.load(f)
                        
                        if isinstance(data, dict):
                            data["user_id"] = user_id
                        
                        with open(new_path, "w", encoding="utf-8") as f:
                            json.dump(data, f, indent=2)
                        
                        json_file.unlink()
                        print(f"   ✅ Migrated: {json_file.name}")
                        migrated_count += 1
                    except Exception as e:
                        print(f"   ❌ Error: {json_file}: {e}")
                        error_count += 1
        except (ValueError, IndexError):
            continue
    
    print(f"   📊 Conversation logs: {migrated_count} migrated, {error_count} errors")


if __name__ == "__main__":
    print("🚀 Starting session_logs migration...\n")
    migrate_session_logs("karthicksundar1510@gmail.com")
    print("\n✅ Migration complete!")

