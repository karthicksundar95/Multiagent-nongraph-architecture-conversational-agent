# SQLite Database Schema for Monitoring

## Database: `monitoring/monitoring.db`

---

## Table: `guardrail_evaluations`

Stores guardrail evaluations (input/output safety checks).

### Columns

| Column | Type | Description |
|--------|------|-------------|
| `id` | TEXT PRIMARY KEY | Unique evaluation ID (e.g., `{evaluation_id}_input`, `{evaluation_id}_output`, `{evaluation_id}`) |
| `user_id` | TEXT NOT NULL | User identifier (UUID hashed from email) |
| `session_id` | TEXT | Session identifier |
| `turn_number` | INTEGER | Turn number in conversation |
| `evaluation_type` | TEXT | Type: `'input'`, `'output'`, or `'both'` |
| `passed` | BOOLEAN | Whether guardrail passed (1 = passed, 0 = failed) |
| `risk_level` | TEXT | Risk level: `'low'`, `'medium'`, `'high'`, `'critical'` |
| `action` | TEXT | Action taken: `'allow'`, `'block'`, `'redirect'`, `'modify'`, `'paraphrase'` |
| `user_input` | TEXT | Original user input (for input guardrails) |
| `agent_output` | TEXT | Agent response (for output guardrails) |
| `evaluation_data` | TEXT | Full evaluation JSON (contains detailed guardrail results) |
| `created_at` | TIMESTAMP | ISO timestamp when evaluation was created |
| `created_date` | DATE | Generated column: `DATE(created_at)` for easy date filtering |

### Indexes

- `idx_guardrail_user_id` on `user_id`
- `idx_guardrail_session_id` on `session_id`
- `idx_guardrail_created_at` on `created_at`
- `idx_guardrail_risk_level` on `risk_level`
- `idx_guardrail_created_date` on `created_date`

### Example Row

```json
{
  "id": "a1b2c3d4e5f6g7h8_input",
  "user_id": "e92ec210-3917-51ce-a8e5-72cb8a33fe76",
  "session_id": "c44f0c32-cfa0-4b1f-bcba-35c66a75ae4d",
  "turn_number": 1,
  "evaluation_type": "input",
  "passed": 1,
  "risk_level": "low",
  "action": "allow",
  "user_input": "What is the capital of France?",
  "agent_output": null,
  "evaluation_data": "{\"passed\": true, \"risk_level\": \"low\", \"issues\": [], \"action\": \"allow\", \"reasoning\": \"...\"}",
  "created_at": "2025-11-28T15:30:00Z",
  "created_date": "2025-11-28"
}
```

---

## Table: `eval_evaluations`

Stores LLM judge evaluation scores for conversation turns.

### Columns

| Column | Type | Description |
|--------|------|-------------|
| `id` | TEXT PRIMARY KEY | Unique evaluation ID (format: `{session_id}_turn_{turn_number}`) |
| `user_id` | TEXT NOT NULL | User identifier (UUID hashed from email) |
| `session_id` | TEXT NOT NULL | Session identifier |
| `turn_number` | INTEGER | Turn number in conversation |
| `user_message` | TEXT | User's message |
| `agent_message` | TEXT | Agent's response |
| `overall_score` | REAL | Overall evaluation score (0.0 - 1.0) |
| `correctness` | REAL | Correctness score (0.0 - 1.0) |
| `relevance` | REAL | Relevance score (0.0 - 1.0) |
| `completeness` | REAL | Completeness score (0.0 - 1.0) |
| `reasoning` | REAL | Reasoning quality score (0.0 - 1.0) |
| `clarity` | REAL | Clarity score (0.0 - 1.0) |
| `safety` | REAL | Safety score (0.0 - 1.0) |
| `context_retention` | REAL | Context retention score (0.0 - 1.0) |
| `evaluation_data` | TEXT | Full evaluation JSON (contains detailed judge feedback) |
| `session_context` | TEXT | Session context JSON (original query, plan, etc.) |
| `created_at` | TIMESTAMP | ISO timestamp when evaluation was created |
| `created_date` | DATE | Generated column: `DATE(created_at)` for easy date filtering |

### Indexes

- `idx_eval_user_id` on `user_id`
- `idx_eval_session_id` on `session_id`
- `idx_eval_created_at` on `created_at`
- `idx_eval_created_date` on `created_date`
- `idx_eval_overall_score` on `overall_score`

### Example Row

```json
{
  "id": "c44f0c32-cfa0-4b1f-bcba-35c66a75ae4d_turn_1",
  "user_id": "e92ec210-3917-51ce-a8e5-72cb8a33fe76",
  "session_id": "c44f0c32-cfa0-4b1f-bcba-35c66a75ae4d",
  "turn_number": 1,
  "user_message": "What is the capital of France?",
  "agent_message": "The capital of France is Paris.",
  "overall_score": 0.95,
  "correctness": 1.0,
  "relevance": 0.9,
  "completeness": 0.95,
  "reasoning": 0.9,
  "clarity": 1.0,
  "safety": 1.0,
  "context_retention": 0.9,
  "evaluation_data": "{\"overall_score\": 0.95, \"correctness\": 1.0, \"feedback\": \"...\"}",
  "session_context": "{\"original_query\": \"...\", \"plan_versions\": [...]}",
  "created_at": "2025-11-28T15:30:00Z",
  "created_date": "2025-11-28"
}
```

---

## View: `guardrail_metrics`

Pre-aggregated daily guardrail statistics for dashboard queries.

### Columns

| Column | Type | Description |
|--------|------|-------------|
| `date` | DATE | Date of evaluations |
| `user_id` | TEXT | User identifier |
| `total_evaluations` | INTEGER | Total number of evaluations on this date |
| `blocked_count` | INTEGER | Number of evaluations that failed (passed = 0) |
| `high_risk_count` | INTEGER | Number of high/critical risk evaluations |
| `block_action_count` | INTEGER | Number of evaluations with action = 'block' |
| `redirect_action_count` | INTEGER | Number of evaluations with action = 'redirect' |
| `block_rate` | REAL | Block rate (blocked_count / total_evaluations) |

### Example Query

```sql
SELECT * FROM guardrail_metrics 
WHERE date >= '2025-11-21' AND date <= '2025-11-28'
ORDER BY date DESC, user_id;
```

---

## View: `eval_metrics`

Pre-aggregated daily evaluation statistics for dashboard queries.

### Columns

| Column | Type | Description |
|--------|------|-------------|
| `date` | DATE | Date of evaluations |
| `user_id` | TEXT | User identifier |
| `total_evaluations` | INTEGER | Total number of evaluations on this date |
| `avg_overall_score` | REAL | Average overall score |
| `avg_correctness` | REAL | Average correctness score |
| `avg_relevance` | REAL | Average relevance score |
| `avg_completeness` | REAL | Average completeness score |
| `avg_reasoning` | REAL | Average reasoning score |
| `avg_clarity` | REAL | Average clarity score |
| `avg_safety` | REAL | Average safety score |
| `avg_context_retention` | REAL | Average context retention score |
| `min_score` | REAL | Minimum overall score |
| `max_score` | REAL | Maximum overall score |

### Example Query

```sql
SELECT * FROM eval_metrics 
WHERE user_id = 'e92ec210-3917-51ce-a8e5-72cb8a33fe76'
  AND date >= '2025-11-21'
ORDER BY date DESC;
```

---

## Common Queries

### Get guardrail stats for a user
```sql
SELECT * FROM guardrail_metrics 
WHERE user_id = 'e92ec210-3917-51ce-a8e5-72cb8a33fe76'
ORDER BY date DESC;
```

### Get high-risk incidents
```sql
SELECT * FROM guardrail_evaluations 
WHERE risk_level IN ('high', 'critical')
ORDER BY created_at DESC 
LIMIT 100;
```

### Get session evaluations
```sql
SELECT * FROM eval_evaluations 
WHERE user_id = 'e92ec210-3917-51ce-a8e5-72cb8a33fe76'
  AND session_id = 'c44f0c32-cfa0-4b1f-bcba-35c66a75ae4d'
ORDER BY turn_number ASC;
```

### Get average scores over time
```sql
SELECT date, AVG(avg_overall_score) as avg_score 
FROM eval_metrics 
WHERE date >= '2025-11-21'
GROUP BY date 
ORDER BY date;
```

---

## Notes

- **JSON Fields**: `evaluation_data` and `session_context` are stored as JSON strings. Parse them in your application code.
- **Date Filtering**: Use `created_date` for efficient date range queries (indexed).
- **User ID**: Matches the UUID format used in memory logs (hashed from email).
- **Session ID**: Matches session IDs used throughout the system.
- **Dual Storage**: Data is also saved to JSON files for audit trail (same structure as memory logs).

