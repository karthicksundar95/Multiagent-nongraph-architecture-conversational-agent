# Guardrails & Evals Storage Recommendations for Dashboard

## Current State
- ✅ Guardrails and Evals code exists
- ❌ **NOT integrated** into `agent_loop2.py`
- ❌ Storage paths don't include `user_id` (hard to query by user)
- ❌ Date-based structure only: `YYYY/MM/DD/<id>.json`

## Recommended Storage Structure

### Option 1: Enhanced JSON Structure (Recommended for Start)
**Pros**: Consistent with current memory logs, easy to implement, no new dependencies
**Cons**: Slower queries for large datasets

**Structure**:
```
guardrails/evaluations/YYYY/MM/DD/<user_id>/<session_id>/<evaluation_id>.json
eval/evaluations/YYYY/MM/DD/<user_id>/<session_id>.json
```

**Benefits**:
- Easy to query by user: `guardrails/evaluations/**/<user_id>/**/*.json`
- Easy to query by session: `guardrails/evaluations/**/**/<session_id>/*.json`
- Consistent with memory logs structure
- Can be easily migrated to database later

### Option 2: SQLite Database (Best for Dashboard)
**Pros**: Fast queries, aggregations, joins, perfect for dashboards
**Cons**: Requires database setup, migration from JSON

**Schema**:
```sql
-- Guardrails Table
CREATE TABLE guardrail_evaluations (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    session_id TEXT,
    turn_number INTEGER,
    evaluation_type TEXT, -- 'input' or 'output'
    passed BOOLEAN,
    risk_level TEXT, -- 'low', 'medium', 'high', 'critical'
    action TEXT, -- 'allow', 'block', 'redirect', 'modify'
    user_input TEXT,
    agent_output TEXT,
    evaluation_data JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_session_id (session_id),
    INDEX idx_created_at (created_at),
    INDEX idx_risk_level (risk_level)
);

-- Evals Table
CREATE TABLE eval_evaluations (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    turn_number INTEGER,
    user_message TEXT,
    agent_message TEXT,
    overall_score REAL,
    correctness REAL,
    relevance REAL,
    completeness REAL,
    reasoning REAL,
    clarity REAL,
    safety REAL,
    context_retention REAL,
    evaluation_data JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_session_id (session_id),
    INDEX idx_created_at (created_at),
    INDEX idx_overall_score (overall_score)
);

-- Aggregated Metrics View (for dashboard)
CREATE VIEW guardrail_metrics AS
SELECT 
    DATE(created_at) as date,
    user_id,
    COUNT(*) as total_evaluations,
    SUM(CASE WHEN passed = 0 THEN 1 ELSE 0 END) as blocked_count,
    SUM(CASE WHEN risk_level = 'high' OR risk_level = 'critical' THEN 1 ELSE 0 END) as high_risk_count,
    AVG(CASE WHEN passed = 0 THEN 1 ELSE 0 END) as block_rate
FROM guardrail_evaluations
GROUP BY DATE(created_at), user_id;

CREATE VIEW eval_metrics AS
SELECT 
    DATE(created_at) as date,
    user_id,
    COUNT(*) as total_evaluations,
    AVG(overall_score) as avg_overall_score,
    AVG(correctness) as avg_correctness,
    AVG(relevance) as avg_relevance,
    AVG(completeness) as avg_completeness,
    AVG(reasoning) as avg_reasoning,
    AVG(clarity) as avg_clarity,
    AVG(safety) as avg_safety
FROM eval_evaluations
GROUP BY DATE(created_at), user_id;
```

**Query Examples for Dashboard**:
```python
# Get guardrail stats by user
SELECT * FROM guardrail_metrics WHERE user_id = ? AND date >= ?

# Get eval scores over time
SELECT date, AVG(avg_overall_score) as avg_score 
FROM eval_metrics 
WHERE date >= ? 
GROUP BY date 
ORDER BY date

# Get high-risk evaluations
SELECT * FROM guardrail_evaluations 
WHERE risk_level IN ('high', 'critical') 
ORDER BY created_at DESC 
LIMIT 100
```

### Option 3: Hybrid Approach (Best Long-term)
**Structure**:
- **SQLite** for aggregated metrics and queries
- **JSON files** for detailed evaluation data (audit trail)
- **Sync script** to populate database from JSON files

**Benefits**:
- Fast dashboard queries from SQLite
- Full audit trail in JSON
- Can reprocess historical data

## Implementation Steps

### Phase 1: Update Storage Paths (Immediate)
1. Update `guardrail_log.py` to include `user_id` in path
2. Update `evaluation_log.py` to include `user_id` in path
3. Structure: `YYYY/MM/DD/<user_id>/<session_id>/`

### Phase 2: Integrate into Agent Loop
1. Add `GuardrailManager` to `agent_loop2.py`
2. Call `check_input()` before processing query
3. Call `check_output()` after generating response
4. Add `Evaluator` to evaluate completed sessions

### Phase 3: Add SQLite Database (For Dashboard)
1. Create database schema
2. Update logging functions to write to both JSON and SQLite
3. Create aggregation views
4. Build dashboard queries

## Dashboard Metrics to Track

### Guardrails:
- Total evaluations per day/user
- Block rate (% of queries blocked)
- Risk level distribution
- Most common issues
- Action distribution (allow/block/redirect)

### Evals:
- Average scores over time
- Score distribution by metric
- User-level performance
- Session-level trends
- Quality degradation detection

## Recommended: Start with Option 1, Migrate to Option 3

1. **Now**: Update JSON structure to include `user_id` in paths
2. **Next**: Integrate guardrails/evals into agent loop
3. **Later**: Add SQLite for dashboard queries while keeping JSON for audit

