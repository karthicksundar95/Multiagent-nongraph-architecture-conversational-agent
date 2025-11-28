# Vector DB Selection Logic

## How the System Determines Which Vector DBs to Query

### 1. **User ID (user_id)**
- **Source**: Email address provided by user at session start
- **Conversion**: Email → UUID via `agent/user_identifier.py` using UUID5 hashing
- **Purpose**: Identifies which user's conversation logs to search
- **Path Component**: `conversation_logs/YYYY/MM/DD/<user_id>/`

**Example Flow:**
```
User enters: "karthicksundar1510@gmail.com"
↓
UUID generated: "aa36ca0f-b436-5685-9bc0-1ba0780fe8b3"
↓
Used to find: conversation_logs/2025/11/27/aa36ca0f-b436-5685-9bc0-1ba0780fe8b3/
```

### 2. **Session ID (session_id)**
- **Source**: Generated when `AgentLoop.run()` is called (new UUID for each query/session)
- **Purpose**: Identifies the current session's vector DB
- **Path Component**: `conversation_logs/YYYY/MM/DD/<user_id>/<session_id>/`

**Example Flow:**
```
New query arrives
↓
Session created: session_id = "59939665-31d9-446b-927b-077488aca59c"
↓
Vector DB path: conversation_logs/2025/11/27/<user_id>/59939665-31d9-446b-927b-077488aca59c/
```

## Vector DB Structure

```
conversation_logs/
  └── 2025/
      └── 11/
          └── 27/
              └── <user_id>/              ← Determined by user email
                  ├── <session_id_1>/     ← Each session has its own vector DB
                  │   ├── index.bin       ← FAISS vector index
                  │   └── metadata.json   ← Query & response summaries
                  ├── <session_id_2>/
                  │   ├── index.bin
                  │   └── metadata.json
                  └── <session_id_3>/
                      ├── index.bin
                      └── metadata.json
```

## Memory Retrieval Logic

### Vector DB Identification Process

**Step 1: Path-Based Location**
- Uses path structure: `conversation_logs/YYYY/MM/DD/<user_id>/<session_id>/`
- Tries today's date first, then searches backwards if not found

**Step 2: Metadata Verification** ⭐ **NEW**
- Reads `metadata.json` from the vector DB directory
- Verifies that `metadata[0].user_id` matches expected `user_id`
- Verifies that `metadata[0].session_id` matches expected `session_id`
- Only proceeds if metadata matches (prevents querying wrong vector DB)

**Step 3: Vector Search**
- Loads `index.bin` (FAISS vector index)
- Performs search operation
- Returns results

### Long-Term Memory (Top 3 Relevant Conversations)
**Which Vector DB is queried?**
- **ONLY** the current `session_id`'s vector DB for the `user_id`
- Path pattern: `conversation_logs/YYYY/MM/DD/<user_id>/<session_id>/index.bin`

**How it works:**
1. System uses current `user_id` and `session_id`
2. Locates vector DB using path structure
3. **Verifies metadata.json to confirm correct user_id and session_id**
4. Queries the specific session's vector DB (tries today's date, then searches backwards)
5. Performs semantic search within that session's conversations
6. Returns top 3 most relevant conversations based on semantic similarity

**Code Location:** `memory/memory_retrieval.py::retrieve_long_term_memory()`

### Short-Term Memory (Last 3 Conversations)
**Which Vector DB is queried?**
- **ONLY** the current `session_id`'s vector DB for the `user_id`
- Path pattern: `conversation_logs/YYYY/MM/DD/<user_id>/<session_id>/index.bin`

**How it works:**
1. System uses current `user_id` and `session_id`
2. Locates vector DB using path structure
3. **Verifies metadata.json to confirm correct user_id and session_id**
4. Queries the specific session's vector DB (tries today's date, then searches backwards)
5. Reads `metadata.json` from that session
6. Returns last 3 conversation turns (sorted by turn_number chronologically)

**Code Location:** `memory/memory_retrieval.py::retrieve_short_term_buffer()`

### Key Difference
- **Long-term**: Uses semantic search to find top 3 relevant conversations
- **Short-term**: Uses chronological order to get last 3 conversations
- **Both**: Query the same vector DB (same user_id and session_id)

## Example Query Flow

```
1. User enters email: "user@example.com"
   → user_id = "aa36ca0f-b436-5685-9bc0-1ba0780fe8b3"

2. New query arrives: "What is Python?"
   → session_id = "59939665-31d9-446b-927b-077488aca59c" (new UUID)

3. Long-term memory retrieval:
   → Queries: conversation_logs/2025/11/27/aa36ca0f-b436-5685-9bc0-1ba0780fe8b3/59939665-31d9-446b-927b-077488aca59c/index.bin
   → Semantic search within current session → Finds top 3 relevant conversations

4. Short-term memory retrieval:
   → Queries: conversation_logs/2025/11/27/aa36ca0f-b436-5685-9bc0-1ba0780fe8b3/59939665-31d9-446b-927b-077488aca59c/index.bin
   → Chronological retrieval from current session → Gets last 3 conversations
```

## Key Points

1. **user_id** is determined once at session start (from email)
2. **session_id** is generated for each new query/session
3. **Long-term memory** queries ONLY the current session_id's vector DB (semantic search)
4. **Short-term memory** queries ONLY the current session_id's vector DB (chronological)
5. Both memory types query the same vector DB but use different selection methods
6. Each session has its own isolated vector DB
7. Vector DBs are organized by date for efficient searching

