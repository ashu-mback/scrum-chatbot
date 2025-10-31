# Query Preview Guide - See Generated SQL

## Overview

The dynamic query system now prints the generated SQL queries for debugging and transparency. This guide shows all the ways to preview SQL queries.

---

## Method 1: Query Preview Demo (No Dependencies)

**Run the demo script:**
```bash
python3 demo_query_preview.py
```

**Example Output:**
```
📝 Simulated Query: 'Show active tasks for Ashish in Sprint 2025_5'

🔍 Extracted Filters:
   • assigned_to = Ashish
   • state = Active
   • sprint = Sprint 2025_5

🔧 Generated SQL:
----------------------------------------------------------------------
   SELECT
       epic_id, epic_title, feature_id, feature_title,
       user_story_id, user_story_title, task_id, task_title,
       state, assigned_to, sprint, ...
   FROM tasks
   WHERE state LIKE ? AND assigned_to LIKE ? AND sprint LIKE ?
   ORDER BY sprint DESC, state
   LIMIT 50
----------------------------------------------------------------------

📊 Parameters: ['%Active%', '%Ashish%', '%Sprint 2025_5%']
```

---

## Method 2: Using QueryAnalyzer.preview_query() (Requires Azure OpenAI)

**Shows LLM extraction + SQL generation without execution:**

```python
from agents.analysis_template import QueryAnalyzer

analyzer = QueryAnalyzer()

# Preview query (prints everything)
result = analyzer.preview_query("Show active tasks for Ashish with overruns")
```

**Output:**
```
======================================================================
SQL QUERY PREVIEW
======================================================================

📝 Original Query:
   Show active tasks for Ashish with overruns

🎯 Target Table: tasks

🔍 Extracted Filters:
   • state = Active
   • assigned_to = Ashish
   • has_overrun = True

🔧 Generated SQL:
----------------------------------------------------------------------
   SELECT ...
   FROM tasks
   WHERE state LIKE ? AND assigned_to LIKE ? AND completed_work > original_estimate
   ORDER BY sprint DESC, state
   LIMIT 50
----------------------------------------------------------------------

📊 Parameters: ['%Active%', '%Ashish%']
======================================================================
```

---

## Method 3: Using QueryAnalyzer.analyze_and_execute() (Verbose Mode)

**Shows extraction + SQL + execution results:**

```python
from agents.analysis_template import QueryAnalyzer
from agents.query_wrappers import QueryWrappers
from agents.data_sync import DataSyncAgent

# Setup
db = DataSyncAgent()
db.sync_from_csv()

analyzer = QueryAnalyzer()
wrappers = QueryWrappers(db.conn)

# Execute with verbose output
result = analyzer.analyze_and_execute(
    "Show stories with high risk",
    wrappers,
    verbose=True  # Default is True
)
```

**Output:**
```
======================================================================
QUERY ANALYSIS & EXECUTION
======================================================================

📝 Original Query:
   Show stories with high risk

🎯 Detected Table: stories

🔍 Extracted Filters:
   • risk: High

🔧 Generated SQL Query:
----------------------------------------------------------------------
   SELECT
       id, title, state, assigned_to, sprint, iteration_path,
       story_points, priority, ...
   FROM stories
   WHERE risk LIKE ?
   ORDER BY sprint DESC, story_points DESC
   LIMIT 50
----------------------------------------------------------------------

📊 Parameters: ['%High%']

✅ Result: Found 5 stories (1 filters applied)
======================================================================
```

---

## Method 4: Manual SQL Generation (No LLM Required)

**Directly use StoredProcedures:**

```python
from agents.stored_procedures import StoredProcedures

# Generate SQL manually
sql, params = StoredProcedures.query_tasks(
    assigned_to="Ashish",
    state="Active",
    sprint="Sprint 2025_5",
    has_overrun=True
)

print("Generated SQL:")
print(sql)
print("\nParameters:")
print(params)
```

**Output:**
```
Generated SQL:
SELECT
    epic_id, epic_title, feature_id, feature_title,
    user_story_id, user_story_title, task_id, task_title,
    state, assigned_to, sprint, ...
FROM tasks
WHERE state LIKE ? AND assigned_to LIKE ? AND sprint LIKE ?
  AND completed_work > original_estimate
ORDER BY sprint DESC, state
LIMIT 50

Parameters:
['%Active%', '%Ashish%', '%Sprint 2025_5%']
```

---

## Method 5: From Query Agent (Integrated System)

**Query agent automatically prints SQL in thinking steps:**

```python
from agents.data_sync import DataSyncAgent
from agents.nlu_engine import NLUEngine
from agents.query_agent import QueryAgent

# Setup
db = DataSyncAgent()
db.sync_from_csv()

nlu = NLUEngine()
agent = QueryAgent(db, nlu, use_dynamic_queries=True)

# Process query (automatically prints SQL in thinking steps)
result = agent.process_query("Show tasks with overruns")

print(result['thinking_steps']['step4'])  # Shows SQL summary
print(result['sql'])  # Full SQL query
```

---

## Method 6: Test Runner (Multiple Examples)

**Run comprehensive tests:**
```bash
python3 test_dynamic_queries.py
```

Shows SQL for:
- Hierarchy queries
- Stories queries (with ranges)
- Tasks queries (with overruns)
- LLM-based extraction (if configured)

---

## API Reference

### QueryAnalyzer.preview_query()

```python
def preview_query(self, user_input: str) -> Dict
```

**Parameters:**
- `user_input` (str): Natural language query

**Returns:**
- Dict with keys: `table`, `filters`, `sql`, `params`, `extraction`

**Prints:**
- Original query
- Target table
- Extracted filters
- Generated SQL
- Parameters

**Example:**
```python
analyzer = QueryAnalyzer()
result = analyzer.preview_query("Show active tasks for Ashish")

# Access components
print(result['table'])    # "tasks"
print(result['filters'])  # {"state": "Active", "assigned_to": "Ashish"}
print(result['sql'])      # Full SQL query
print(result['params'])   # ['%Active%', '%Ashish%']
```

---

### QueryAnalyzer.analyze_and_execute()

```python
def analyze_and_execute(self, user_input: str, query_wrappers, verbose=True) -> Dict
```

**Parameters:**
- `user_input` (str): Natural language query
- `query_wrappers` (QueryWrappers): Database connection wrapper
- `verbose` (bool): If True, prints detailed output (default: True)

**Returns:**
- Dict with query results including: `message`, `data`, `sql`, `params`, `filter_count`, `row_count`

**Prints (if verbose=True):**
- Query analysis
- Extracted filters
- Generated SQL
- Parameters
- Execution results

**Example:**
```python
# Verbose output (default)
result = analyzer.analyze_and_execute(query, wrappers)

# Silent mode
result = analyzer.analyze_and_execute(query, wrappers, verbose=False)
```

---

## Query Examples with Expected SQL

### 1. Simple Filter Query

**Input:** `"Show active tasks"`

**Extracted Filters:**
```python
{"state": "Active"}
```

**Generated SQL:**
```sql
SELECT * FROM tasks
WHERE state LIKE ?
ORDER BY sprint DESC, state
LIMIT 50

Parameters: ['%Active%']
```

---

### 2. Multi-Filter Query

**Input:** `"Show active tasks for Ashish in Sprint 2025_5"`

**Extracted Filters:**
```python
{
    "state": "Active",
    "assigned_to": "Ashish",
    "sprint": "Sprint 2025_5"
}
```

**Generated SQL:**
```sql
SELECT * FROM tasks
WHERE state LIKE ? AND assigned_to LIKE ? AND sprint LIKE ?
ORDER BY sprint DESC, state
LIMIT 50

Parameters: ['%Active%', '%Ashish%', '%Sprint 2025_5%']
```

---

### 3. Range Query

**Input:** `"Show stories with 3 to 5 points for Shruti"`

**Extracted Filters:**
```python
{
    "assigned_to": "Shruti",
    "story_points_min": 3.0,
    "story_points_max": 5.0
}
```

**Generated SQL:**
```sql
SELECT * FROM stories
WHERE assigned_to LIKE ? AND story_points >= ? AND story_points <= ?
ORDER BY sprint DESC, story_points DESC
LIMIT 50

Parameters: ['%Shruti%', 3.0, 5.0]
```

---

### 4. Special Filter Query

**Input:** `"Show tasks with overruns"`

**Extracted Filters:**
```python
{"has_overrun": true}
```

**Generated SQL:**
```sql
SELECT *,
    (completed_work - original_estimate) as overrun
FROM tasks
WHERE completed_work > original_estimate
ORDER BY sprint DESC, state
LIMIT 50

Parameters: []
```

---

### 5. Hierarchy Query

**Input:** `"Show hierarchy for Chatbot epic with active features"`

**Extracted Filters:**
```python
{
    "epic_title": "Chatbot",
    "feature_state": "Active"
}
```

**Generated SQL:**
```sql
SELECT * FROM hierarchy
WHERE epic_title LIKE ? AND feature_state LIKE ?
ORDER BY epic_title, feature_title, story_title
LIMIT 50

Parameters: ['%Chatbot%', '%Active%']
```

---

## Understanding the Output

### Filters
- **Extracted from natural language** by LLM
- **Set to null** if not mentioned in query
- **Multiple filters** combined with AND

### Parameters
- **Parameterized queries** prevent SQL injection
- **LIKE operator** uses `%value%` for text matching
- **Exact match** for numeric values

### SQL Structure
```sql
SELECT [columns]
FROM [table]
WHERE [filter1] AND [filter2] AND ...
ORDER BY [relevant columns]
LIMIT [default: 50]
```

---

## Tips & Best Practices

### 1. Use preview_query() for Testing
```python
# Test without executing
result = analyzer.preview_query("your query here")
```

### 2. Check Extracted Filters
```python
result = analyzer.preview_query("Show active tasks")
print(result['filters'])  # See what was extracted
```

### 3. Verify SQL Before Execution
```python
# Preview first
preview = analyzer.preview_query(query)
print(preview['sql'])

# Then execute
result = analyzer.analyze_and_execute(query, wrappers)
```

### 4. Debug Failed Queries
```python
result = analyzer.preview_query(query)

if not result['filters']:
    print("⚠ No filters extracted - query may be too ambiguous")
    print("Try rephrasing with explicit keywords")
```

---

## Troubleshooting

### Issue: No SQL printed

**Cause:** `verbose=False` in `analyze_and_execute()`

**Solution:**
```python
# Enable verbose output
result = analyzer.analyze_and_execute(query, wrappers, verbose=True)
```

---

### Issue: Wrong filters extracted

**Cause:** Ambiguous query or unsupported filter keywords

**Solution:**
```python
# Check what was extracted
result = analyzer.preview_query(query)
print("Extracted:", result['filters'])

# Rephrase with explicit keywords
"Show tasks" → "Show tasks with state Active"
"Ashish's work" → "Show tasks for Ashish"
```

---

### Issue: Empty parameters list

**Cause:** No filters provided or special filters only (like has_overrun)

**Solution:** This is normal for queries without text filters:
```python
# No parameters needed
sql = "SELECT * FROM tasks WHERE completed_work > original_estimate"
params = []  # No parameters - condition is hardcoded
```

---

## Quick Reference

| Method | Requires LLM | Requires DB | Prints SQL | Executes Query |
|--------|--------------|-------------|------------|----------------|
| `demo_query_preview.py` | No | No | ✅ | No |
| `preview_query()` | ✅ | No | ✅ | No |
| `analyze_and_execute()` | ✅ | ✅ | ✅ | ✅ |
| `StoredProcedures.query_*()` | No | No | No (manual) | No |
| `test_dynamic_queries.py` | Optional | Optional | ✅ | Optional |

---

## Next Steps

1. **Try the demo:** `python3 demo_query_preview.py`
2. **Review examples:** See SQL for common queries
3. **Test your queries:** Use `preview_query()` before execution
4. **Read docs:** See `ANALYSIS_TEMPLATE_README.md` for details

---

**Last Updated:** 2025-01-30
**Related Files:** `analysis_template.py`, `stored_procedures.py`, `query_wrappers.py`
