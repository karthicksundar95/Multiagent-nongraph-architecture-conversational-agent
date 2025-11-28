# Metadata Verification for Vector DB Selection

## Overview

The system uses **metadata verification** to ensure it queries the correct vector DB. This prevents errors from:
- Incorrect path matching
- Multiple sessions with similar names
- Data corruption or misplacement

## How It Works

### 1. Metadata Structure

Each vector DB has a `metadata.json` file with entries like:

```json
[
  {
    "entry_id": "...",
    "user_id": "aa36ca0f-b436-5685-9bc0-1ba0780fe8b3",
    "session_id": "14f7dc1f-4d20-47c7-a532-b65ac67ed6fc",
    "turn_number": 1,
    "query_summary": "...",
    "response_summary": "...",
    "timestamp": "..."
  }
]
```

### 2. Verification Process

**Method:** `_verify_vector_db_identity()`

**Steps:**
1. Read `metadata.json` from the vector DB directory
2. Extract `user_id` and `session_id` from the first entry
3. Compare with expected `user_id` and `session_id`
4. Return `True` only if both match

**Code:**
```python
def _verify_vector_db_identity(
    self,
    metadata_file: Path,
    expected_user_id: str,
    expected_session_id: Optional[str] = None
) -> bool:
    metadata = json.loads(metadata_file.read_text())
    first_entry = metadata[0]
    
    # Verify user_id matches
    if first_entry.get("user_id") != expected_user_id:
        return False
    
    # Verify session_id matches (if specified)
    if expected_session_id and first_entry.get("session_id") != expected_session_id:
        return False
    
    return True
```

### 3. When Verification Happens

**Before Searching:**
- `search_conversations()` - Verifies before semantic search
- `get_last_conversations()` - Verifies before reading metadata

**What Happens if Verification Fails:**
- Vector DB is skipped
- Warning message is logged
- Search continues to next candidate (if searching multiple)

## Benefits

1. **Accuracy**: Ensures we query the correct user's and session's data
2. **Safety**: Prevents cross-contamination between sessions
3. **Debugging**: Clear error messages when mismatches occur
4. **Reliability**: Works even if directory structure is inconsistent

## Example Flow

```
1. System wants to query: user_id="abc", session_id="xyz"
2. Finds path: conversation_logs/2025/11/27/abc/xyz/
3. Reads metadata.json
4. Checks: metadata[0].user_id == "abc" ✓
5. Checks: metadata[0].session_id == "xyz" ✓
6. Verification passed → Proceeds with search
```

If verification fails:
```
⚠️ Vector DB identity mismatch: conversation_logs/2025/11/27/abc/xyz/
→ Skips this vector DB
→ Continues searching or returns empty results
```

