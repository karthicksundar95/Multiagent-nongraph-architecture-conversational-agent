"""
Cleanup script to remove empty conversation log directories that were created unnecessarily.
Removes directories that don't contain index.bin or metadata.json files.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))


def cleanup_empty_directories(base_dir: str = "memory/conversation_logs", dry_run: bool = False):
    """
    Remove empty session directories that don't contain vector DB files.
    
    Args:
        base_dir: Base directory for conversation logs
        dry_run: If True, only show what would be removed without actually removing
    """
    base_path = Path(base_dir)
    if not base_path.exists():
        print(f"❌ Directory {base_dir} does not exist")
        return
    
    removed_count = 0
    kept_count = 0
    
    print("🧹 Cleaning up empty conversation log directories...\n")
    
    # Find all session directories (YYYY/MM/DD/user_id/session_id/)
    for year_dir in base_path.glob("*"):
        if not year_dir.is_dir() or not year_dir.name.isdigit():
            continue
        
        for month_dir in year_dir.glob("*"):
            if not month_dir.is_dir():
                continue
            
            for day_dir in month_dir.glob("*"):
                if not day_dir.is_dir():
                    continue
                
                for user_dir in day_dir.glob("*"):
                    if not user_dir.is_dir():
                        continue
                    
                    for session_dir in user_dir.glob("*"):
                        if not session_dir.is_dir():
                            continue
                        
                        # Check if directory has vector DB files
                        index_file = session_dir / "index.bin"
                        metadata_file = session_dir / "metadata.json"
                        
                        if not index_file.exists() and not metadata_file.exists():
                            # Empty directory - can be removed
                            if dry_run:
                                print(f"  [DRY RUN] Would remove: {session_dir}")
                            else:
                                try:
                                    session_dir.rmdir()  # Only removes if empty
                                    print(f"  ✅ Removed: {session_dir}")
                                    removed_count += 1
                                except OSError as e:
                                    # Directory not empty or other error
                                    print(f"  ⚠️  Could not remove {session_dir}: {e}")
                        else:
                            kept_count += 1
    
    # Also remove empty user directories and date directories
    for year_dir in base_path.glob("*"):
        if not year_dir.is_dir() or not year_dir.name.isdigit():
            continue
        
        for month_dir in year_dir.glob("*"):
            if not month_dir.is_dir():
                continue
            
            for day_dir in month_dir.glob("*"):
                if not day_dir.is_dir():
                    continue
                
                # Check if day directory is empty (no user directories)
                day_empty = True
                for user_dir in day_dir.glob("*"):
                    if not user_dir.is_dir():
                        continue
                    
                    # Check if user directory is empty
                    try:
                        if not any(user_dir.iterdir()):
                            if dry_run:
                                print(f"  [DRY RUN] Would remove empty user dir: {user_dir}")
                            else:
                                user_dir.rmdir()
                                print(f"  ✅ Removed empty user dir: {user_dir}")
                        else:
                            day_empty = False
                    except OSError:
                        day_empty = False  # Directory not empty or other error
                
                # If day directory is now empty, remove it
                if day_empty:
                    try:
                        if not any(day_dir.iterdir()):
                            if dry_run:
                                print(f"  [DRY RUN] Would remove empty date dir: {day_dir}")
                            else:
                                day_dir.rmdir()
                                print(f"  ✅ Removed empty date dir: {day_dir}")
                    except OSError:
                        pass  # Directory not empty or other error
    
    print(f"\n📊 Cleanup Summary:")
    print(f"   ✅ Removed: {removed_count} empty session directory(ies)")
    print(f"   📁 Kept: {kept_count} directory(ies) with vector DB files")
    
    if dry_run:
        print(f"\n⚠️  This was a DRY RUN. No actual changes were made.")
        print(f"   Run without --dry-run to perform the cleanup.")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Cleanup empty conversation log directories")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be removed without actually doing it"
    )
    parser.add_argument(
        "--base-dir",
        default="memory/conversation_logs",
        help="Base directory for conversation logs (default: memory/conversation_logs)"
    )
    
    args = parser.parse_args()
    
    cleanup_empty_directories(
        base_dir=args.base_dir,
        dry_run=args.dry_run
    )

