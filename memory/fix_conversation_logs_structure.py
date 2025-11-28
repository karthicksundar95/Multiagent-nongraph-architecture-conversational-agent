"""
Script to ensure conversation_logs follow the structure: YYYY/MM/DD/<user_id>/<session_id>/
Migrates any directories that don't have user_id in the path.
"""

import json
import shutil
import sys
from pathlib import Path
from typing import Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from agent.user_identifier import email_to_user_id


def find_orphaned_sessions(base_dir: str = "memory/conversation_logs") -> list:
    """
    Find session directories that are directly under date directories (missing user_id).
    Structure: conversation_logs/YYYY/MM/DD/<session_id>/ (WRONG)
    Should be: conversation_logs/YYYY/MM/DD/<user_id>/<session_id>/ (CORRECT)
    """
    base_path = Path(base_dir)
    orphaned = []
    
    # Look for directories at depth 4 (YYYY/MM/DD/<session_id>)
    for year_dir in base_path.glob("*"):
        if not year_dir.is_dir() or not year_dir.name.isdigit():
            continue
        
        for month_dir in year_dir.glob("*"):
            if not month_dir.is_dir():
                continue
            
            for day_dir in month_dir.glob("*"):
                if not day_dir.is_dir():
                    continue
                
                # Check if there are directories directly under day_dir that look like session IDs (UUIDs)
                for item in day_dir.iterdir():
                    if item.is_dir():
                        # Check if it looks like a UUID (session_id) and not a user_id
                        # UUIDs are typically 36 chars with dashes
                        if len(item.name) == 36 and item.name.count('-') == 4:
                            # Check if it has index.bin or metadata.json (vector DB)
                            if (item / "index.bin").exists() or (item / "metadata.json").exists():
                                # This is likely an orphaned session directory
                                # Check if there's already a user_id directory
                                user_id_dirs = [d for d in day_dir.iterdir() 
                                              if d.is_dir() and d.name != item.name 
                                              and len(d.name) == 36 and d.name.count('-') == 4]
                                
                                # If this directory is directly under day_dir and has vector DB files,
                                # it's orphaned (missing user_id level)
                                orphaned.append({
                                    "path": item,
                                    "year": year_dir.name,
                                    "month": month_dir.name,
                                    "day": day_dir.name,
                                    "session_id": item.name
                                })
    
    return orphaned


def migrate_orphaned_sessions(
    orphaned_sessions: list,
    default_email: str = "karthicksundar1510@gmail.com"
):
    """
    Migrate orphaned session directories to include user_id in path.
    """
    user_id = email_to_user_id(default_email)
    migrated_count = 0
    error_count = 0
    
    print(f"🔄 Migrating orphaned sessions to include user_id: {user_id}\n")
    
    for orphaned in orphaned_sessions:
        old_path = orphaned["path"]
        session_id = orphaned["session_id"]
        year = orphaned["year"]
        month = orphaned["month"]
        day = orphaned["day"]
        
        # New path with user_id
        new_path = (
            old_path.parent.parent.parent.parent  # base_dir
            / year
            / month
            / day
            / user_id
            / session_id
        )
        
        print(f"📦 Migrating: {old_path.name}")
        print(f"   From: {old_path}")
        print(f"   To:   {new_path}")
        
        try:
            # Create new directory structure
            new_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Move the directory
            if new_path.exists():
                print(f"   ⚠️  Target already exists, merging...")
                # Merge contents
                for item in old_path.iterdir():
                    dest = new_path / item.name
                    if item.is_file():
                        if dest.exists():
                            print(f"   ⚠️  File {item.name} already exists in target, skipping")
                        else:
                            shutil.copy2(item, dest)
                    elif item.is_dir():
                        if dest.exists():
                            print(f"   ⚠️  Directory {item.name} already exists in target, skipping")
                        else:
                            shutil.copytree(item, dest)
                # Remove old directory after merging
                shutil.rmtree(old_path)
            else:
                shutil.move(str(old_path), str(new_path))
            
            # Update metadata.json if it exists to ensure user_id is correct
            metadata_file = new_path / "metadata.json"
            if metadata_file.exists():
                try:
                    with open(metadata_file, "r", encoding="utf-8") as f:
                        metadata = json.load(f)
                    
                    # Update user_id in all entries
                    updated = False
                    for entry in metadata:
                        if entry.get("user_id") != user_id:
                            entry["user_id"] = user_id
                            updated = True
                    
                    if updated:
                        with open(metadata_file, "w", encoding="utf-8") as f:
                            json.dump(metadata, f, indent=2)
                        print(f"   ✅ Updated metadata.json with correct user_id")
                except Exception as e:
                    print(f"   ⚠️  Error updating metadata.json: {e}")
            
            migrated_count += 1
            print(f"   ✅ Migrated successfully\n")
            
        except Exception as e:
            print(f"   ❌ Error migrating: {e}\n")
            error_count += 1
    
    print(f"📊 Migration Summary:")
    print(f"   ✅ Migrated: {migrated_count} session(s)")
    print(f"   ❌ Errors: {error_count} session(s)")


def verify_structure(base_dir: str = "memory/conversation_logs"):
    """
    Verify that all conversation logs follow the correct structure.
    """
    base_path = Path(base_dir)
    issues = []
    
    print("🔍 Verifying conversation_logs structure...\n")
    
    for year_dir in base_path.glob("*"):
        if not year_dir.is_dir() or not year_dir.name.isdigit():
            continue
        
        for month_dir in year_dir.glob("*"):
            if not month_dir.is_dir():
                continue
            
            for day_dir in month_dir.glob("*"):
                if not day_dir.is_dir():
                    continue
                
                # Check each item in day_dir
                for item in day_dir.iterdir():
                    if item.is_dir():
                        # Check if it's a user_id directory (should contain session_id directories)
                        # Or if it's a session_id directory directly (WRONG)
                        has_vector_db = (item / "index.bin").exists() or (item / "metadata.json").exists()
                        
                        if has_vector_db:
                            # This is a session directory directly under day_dir (WRONG structure)
                            issues.append({
                                "type": "missing_user_id",
                                "path": item,
                                "expected": f"{day_dir}/<user_id>/{item.name}/"
                            })
    
    if issues:
        print(f"⚠️  Found {len(issues)} structure issue(s):\n")
        for issue in issues:
            print(f"   ❌ {issue['path']}")
            print(f"      Expected: {issue['expected']}\n")
        return False
    else:
        print("✅ All conversation logs follow correct structure!")
        print("   Format: conversation_logs/YYYY/MM/DD/<user_id>/<session_id>/")
        return True


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Fix conversation_logs structure")
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Only verify structure without migrating"
    )
    parser.add_argument(
        "--email",
        default="karthicksundar1510@gmail.com",
        help="Email to use for user_id (default: karthicksundar1510@gmail.com)"
    )
    
    args = parser.parse_args()
    
    if args.verify_only:
        verify_structure()
    else:
        # First verify
        is_correct = verify_structure()
        
        if not is_correct:
            print("\n" + "="*70)
            print("Found structure issues. Migrating...")
            print("="*70 + "\n")
            
            orphaned = find_orphaned_sessions()
            if orphaned:
                migrate_orphaned_sessions(orphaned, default_email=args.email)
            else:
                print("ℹ️  No orphaned sessions found")
        else:
            print("\n✅ Structure is already correct!")

