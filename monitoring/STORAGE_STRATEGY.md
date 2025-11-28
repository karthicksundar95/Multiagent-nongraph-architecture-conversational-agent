# Storage Strategy: Hybrid Approach for Langfuse & Custom Dashboards

## Current Approach: **Hybrid (Best of Both Worlds)**

We use a **hybrid approach** that combines:
1. **Normalized columns** for key metrics (fast queries)
2. **JSON columns** for full details (audit trail & Langfuse export)

---

## Why Hybrid?

### ✅ **For Custom Dashboards** (Fast Queries)
- Key metrics in **separate columns** → Fast SQL queries, aggregations, filtering
- Example: `SELECT AVG(overall_score) FROM eval_evaluations WHERE user_id = ?`
- Indexed columns → Fast performance

### ✅ **For Langfuse Export** (Full Context)
- Full JSON in `evaluation_data` → Easy export to Langfuse format
- Preserves all details, nested structures, metadata
- Matches Langfuse's trace format

### ✅ **For Audit Trail**
- Full JSON preserves complete evaluation context
- Can reconstruct exact evaluation state
- No data loss

---

## Current Schema Analysis

### Guardrails Table ✅ **Already Hybrid**

**Normalized Columns** (for queries):
- `passed`, `risk_level`, `action` → Fast filtering/aggregation
- `user_id`, `session_id`, `turn_number` → Fast joins

**JSON Column** (for details):
- `evaluation_data` → Full guardrail result with all fields

**Example Query** (Fast):
```sql
-- Fast query using normalized columns
SELECT COUNT(*) as blocked_count, risk_level
FROM guardrail_evaluations
WHERE risk_level IN ('high', 'critical')
GROUP BY risk_level;
```

**Example Export** (Full):
```python
# Export to Langfuse format
for row in guardrail_evaluations:
    langfuse_trace = {
        "id": row['id'],
        "metadata": json.loads(row['evaluation_data']),  # Full details
        "passed": row['passed'],  # Key metric
        "risk_level": row['risk_level']  # Key metric
    }
```

---

### Evals Table ✅ **Already Hybrid**

**Normalized Columns** (for queries):
- `overall_score`, `correctness`, `relevance`, etc. → Fast aggregations
- All score fields indexed → Fast filtering

**JSON Columns** (for details):
- `evaluation_data` → Full judge evaluation with feedback
- `session_context` → Full session context

**Example Query** (Fast):
```sql
-- Fast aggregation using normalized columns
SELECT 
    AVG(overall_score) as avg_score,
    AVG(correctness) as avg_correctness,
    COUNT(*) as total
FROM eval_evaluations
WHERE created_date >= '2025-11-21';
```

**Example Export** (Full):
```python
# Export to Langfuse format
for row in eval_evaluations:
    langfuse_score = {
        "name": "overall_score",
        "value": row['overall_score'],  # Key metric
        "comment": json.loads(row['evaluation_data']).get('feedback'),  # From JSON
        "metadata": json.loads(row['evaluation_data'])  # Full details
    }
```

---

## Comparison: Pure JSON vs Hybrid

### ❌ **Pure JSON Approach** (Not Recommended)
```sql
CREATE TABLE eval_evaluations (
    id TEXT PRIMARY KEY,
    user_id TEXT,
    evaluation_data TEXT  -- ONLY JSON, no separate columns
);
```

**Problems:**
- Slow queries: `SELECT AVG(JSON_EXTRACT(evaluation_data, '$.overall_score'))` 
- Hard to index nested fields
- Complex SQL for aggregations
- Not optimal for dashboards

### ✅ **Hybrid Approach** (Current - Recommended)
```sql
CREATE TABLE eval_evaluations (
    id TEXT PRIMARY KEY,
    user_id TEXT,
    overall_score REAL,  -- Normalized for fast queries
    correctness REAL,    -- Normalized for fast queries
    evaluation_data TEXT -- Full JSON for export/audit
);
```

**Benefits:**
- Fast queries on key metrics
- Easy Langfuse export from JSON
- Best of both worlds

---

## Langfuse Compatibility

Langfuse uses JSON-like structures for traces and scores. Our hybrid approach maps perfectly:

### Guardrails → Langfuse Trace
```python
# Export guardrail to Langfuse
langfuse.trace(
    id=row['id'],
    metadata={
        **json.loads(row['evaluation_data']),  # Full details from JSON
        "passed": row['passed'],  # Key metric from column
        "risk_level": row['risk_level']  # Key metric from column
    }
)
```

### Evals → Langfuse Score
```python
# Export eval to Langfuse
langfuse.score(
    trace_id=row['session_id'],
    name="overall_score",
    value=row['overall_score'],  # From normalized column
    comment=json.loads(row['evaluation_data']).get('feedback'),  # From JSON
    metadata=json.loads(row['evaluation_data'])  # Full details
)
```

---

## Recommendation: **Keep Current Hybrid Approach** ✅

### Current Schema is Optimal Because:

1. **Fast Dashboard Queries**
   - Key metrics in columns → Fast aggregations
   - Indexed columns → Fast filtering
   - Views for pre-aggregated metrics

2. **Easy Langfuse Export**
   - Full JSON preserves all details
   - Can map to Langfuse format easily
   - No data loss

3. **Future-Proof**
   - Can add new columns for new key metrics
   - JSON remains flexible for evolving fields
   - Best of both worlds

---

## Optional Enhancement: JSON Indexes (SQLite 3.38+)

If you need to query nested JSON fields frequently, you can add generated columns:

```sql
-- Example: Extract nested field as generated column
ALTER TABLE guardrail_evaluations
ADD COLUMN toxicity_score REAL 
GENERATED ALWAYS AS (JSON_EXTRACT(evaluation_data, '$.toxicity_score')) STORED;

CREATE INDEX idx_toxicity_score ON guardrail_evaluations(toxicity_score);
```

But this is only needed if you frequently query nested fields. For most use cases, the current hybrid approach is optimal.

---

## Conclusion

**Current schema is already optimal** for both:
- ✅ Custom dashboards (fast queries on normalized columns)
- ✅ Langfuse export (full JSON for complete context)
- ✅ Audit trail (full JSON preserves everything)

**No changes needed!** The hybrid approach gives you the best performance and flexibility.

