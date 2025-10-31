# Dynamic Column Selection Guide

## Overview

The query system now **intelligently selects which columns to display** based on:
1. **User query context** (keywords like "overrun", "effort", "risk")
2. **Active filters** (what you're filtering by)
3. **Column importance** (always show essential columns)

**Result:** Instead of showing all 24+ columns, you see only **7-11 relevant columns**.

---

## Before vs After

### ❌ **Before (Show All Columns)**

```sql
SELECT
    epic_id, epic_title, feature_id, feature_title,
    user_story_id, user_story_title, task_id, task_title,
    state, assigned_to, sprint, iteration_path, area_path,
    original_estimate, remaining_work, completed_work,
    (completed_work - original_estimate) as overrun,
    priority, activity, created_date, activated_date,
    closed_date, tags, description
FROM tasks
WHERE assigned_to LIKE '%Ashish%'
```
**Problems:** 24 columns, cluttered output, slow display

---

### ✅ **After (Smart Column Selection)**

```sql
SELECT
    task_title,
    state,
    assigned_to,
    sprint,
    user_story_title,
    feature_title,
    epic_title
FROM tasks
WHERE assigned_to LIKE '%Ashish%'
```
**Benefits:** 7 relevant columns, clean output, faster

---

## Column Categories

### **Tasks Table**

| Category | Columns | When Shown |
|----------|---------|------------|
| **Essential** (Always) | task_title, state, assigned_to, sprint | Always |
| **Context** | user_story_title, feature_title, epic_title | Always |
| **Effort** | original_estimate, remaining_work, completed_work, overrun | When query mentions "overrun", "effort", "hours" |
| **Metadata** | task_id, priority, activity, tags | When filtering by these |
| **Dates** | created_date, activated_date, closed_date | When query mentions dates |

---

### **Stories Table**

| Category | Columns | When Shown |
|----------|---------|------------|
| **Essential** (Always) | title, state, assigned_to, sprint, story_points | Always |
| **Context** | priority, risk | Always |
| **Effort** | original_estimate, remaining_work, completed_work | When filtering by effort |
| **Metadata** | id, tags, value_area | When filtering by these |
| **Dates** | created_date, closed_date, activated_date, resolved_date | When query mentions dates |

---

### **Hierarchy Table**

| Category | Columns | When Shown |
|----------|---------|------------|
| **Essential** (Always) | epic_title, feature_title, story_title, story_state, story_assigned_to | Always |
| **Context** | epic_state, feature_state | Always |
| **Metadata** | epic_id, feature_id, story_id, story_url | When filtering by IDs |

---

## Examples

### Example 1: Simple Query

**Input:**
```
"Show active tasks for Ashish"
```

**Columns Selected (7):**
```
- task_title          ✓ Essential
- state               ✓ Essential
- assigned_to         ✓ Essential
- sprint              ✓ Essential
- user_story_title    ✓ Context
- feature_title       ✓ Context
- epic_title          ✓ Context
```

**SQL:**
```sql
SELECT
    task_title,
    state,
    assigned_to,
    sprint,
    user_story_title,
    feature_title,
    epic_title
FROM tasks
WHERE state LIKE '%Active%' AND assigned_to LIKE '%Ashish%'
```

---

### Example 2: Effort Query (with "overrun" keyword)

**Input:**
```
"Show tasks with overruns"
```

**Columns Selected (11):**
```
- task_title            ✓ Essential
- state                 ✓ Essential
- assigned_to           ✓ Essential
- sprint                ✓ Essential
- user_story_title      ✓ Context
- feature_title         ✓ Context
- epic_title            ✓ Context
- original_estimate     ✓ Effort (added)
- remaining_work        ✓ Effort (added)
- completed_work        ✓ Effort (added)
- overrun               ✓ Effort (calculated)
```

**SQL:**
```sql
SELECT
    task_title,
    state,
    assigned_to,
    sprint,
    user_story_title,
    feature_title,
    epic_title,
    original_estimate,
    remaining_work,
    completed_work,
    (completed_work - original_estimate) as overrun
FROM tasks
WHERE completed_work > original_estimate
```

---

### Example 3: Risk Query

**Input:**
```
"Show stories with high risk"
```

**Columns Selected (10):**
```
- title               ✓ Essential
- state               ✓ Essential
- assigned_to         ✓ Essential
- sprint              ✓ Essential
- story_points        ✓ Essential
- priority            ✓ Context
- risk                ✓ Context (filtered)
- id                  ✓ Metadata (risk filter adds metadata)
- tags                ✓ Metadata
- value_area          ✓ Metadata
```

---

### Example 4: Hierarchy Query

**Input:**
```
"Show hierarchy for Chatbot epic"
```

**Columns Selected (7):**
```
- epic_title          ✓ Essential
- feature_title       ✓ Essential
- story_title         ✓ Essential
- story_state         ✓ Essential
- story_assigned_to   ✓ Essential
- epic_state          ✓ Context (epic filter)
- feature_state       ✓ Context
```

---

## How It Works

### 1. **Extract Query Context**

```python
from agents.column_selector import ColumnSelector

columns = ColumnSelector.select_columns(
    table="tasks",
    filters={"state": "Active", "assigned_to": "Ashish"},
    user_query="Show active tasks for Ashish"
)

# Result: ['task_title', 'state', 'assigned_to', 'sprint', ...]
```

### 2. **Keyword Detection**

| Keyword in Query | Columns Added |
|------------------|---------------|
| "overrun", "effort", "hours" | original_estimate, remaining_work, completed_work, overrun |
| "risk", "priority" | risk, priority, tags, value_area |
| "epic", "feature", "hierarchy" | epic_title, feature_title, (context columns) |
| "date", "when", "created" | created_date, closed_date, activated_date |

### 3. **Filter-Based Addition**

| Filter Applied | Columns Added |
|----------------|---------------|
| `has_overrun=True` | Effort columns |
| `epic_title=X` | epic_state, feature_state |
| `risk=High` | Metadata columns |
| `tags=Backend` | tags column |

---

## Configuration

### **Default Column Sets**

**Tasks (Default: 7 columns)**
```python
["task_title", "state", "assigned_to", "sprint",
 "user_story_title", "feature_title", "epic_title"]
```

**Stories (Default: 5 columns)**
```python
["title", "state", "assigned_to", "sprint", "story_points"]
```

**Hierarchy (Default: 5 columns)**
```python
["epic_title", "feature_title", "story_title",
 "story_state", "story_assigned_to"]
```

### **Override Column Selection**

```python
from agents.stored_procedures import StoredProcedures

# Manual column specification
sql, params = StoredProcedures.query_tasks(
    assigned_to="Ashish",
    columns=["task_title", "state", "sprint"]  # Override
)
```

---

## Testing

### **Test Column Selector**

```bash
python3 agents/column_selector.py
```

**Output:**
```
Test 1: Show active tasks for Ashish
----------------------------------------------------------------------
Selected Columns (7):
  - task_title
  - state
  - assigned_to
  - sprint
  - user_story_title
  - feature_title
  - epic_title
```

### **Verify in Demo**

```python
from agents.column_selector import ColumnSelector

# Test different scenarios
test_cases = [
    ("Show tasks with overruns", "tasks", {"has_overrun": True}),
    ("Show stories with high risk", "stories", {"risk": "High"}),
    ("Show hierarchy for Chatbot", "hierarchy", {"epic_title": "Chatbot"})
]

for query, table, filters in test_cases:
    columns = ColumnSelector.select_columns(table, filters, query)
    print(f"{query} → {len(columns)} columns")
```

---

## Benefits

### ✅ **Cleaner Output**
- 7-11 columns instead of 24+
- Faster to read and understand
- Less horizontal scrolling

### ✅ **Context-Aware**
- Shows effort columns only when relevant
- Includes hierarchy when filtering by epic/feature
- Adds metadata when needed

### ✅ **Performance**
- Smaller result sets
- Faster query execution
- Less data transfer

### ✅ **Flexibility**
- Automatic selection based on query
- Manual override if needed
- Easy to extend with new categories

---

## API Reference

### **ColumnSelector.select_columns()**

```python
def select_columns(
    table: str,
    filters: Dict,
    user_query: str = ""
) -> List[str]
```

**Parameters:**
- `table` (str): Target table ("tasks", "stories", "hierarchy")
- `filters` (Dict): Applied filters
- `user_query` (str): Original user query for keyword detection

**Returns:**
- `List[str]`: Ordered list of column names to SELECT

**Example:**
```python
columns = ColumnSelector.select_columns(
    "tasks",
    {"state": "Active", "has_overrun": True},
    "Show active tasks with time overruns"
)
# Returns: ['task_title', 'state', 'assigned_to', 'sprint',
#           'user_story_title', 'feature_title', 'epic_title',
#           'original_estimate', 'remaining_work', 'completed_work', 'overrun']
```

---

## Customization

### **Add New Category**

Edit `agents/column_selector.py`:

```python
TASK_COLUMNS = {
    "essential": [...],
    "context": [...],
    "effort": [...],
    "custom_category": [  # New category
        "custom_column1",
        "custom_column2"
    ]
}
```

### **Add New Keyword Trigger**

```python
# In select_columns() method
if any(word in query_lower for word in ["custom", "special"]):
    if "custom_category" in columns_def:
        selected.update(columns_def["custom_category"])
```

---

## Troubleshooting

### Issue: Too many columns shown

**Solution:** Check if your query has broad keywords
```python
# Broad keyword → more columns
"Show all task details with dates and effort"  # Many keywords

# Specific → fewer columns
"Show active tasks"  # Only essentials
```

### Issue: Missing expected column

**Solution:** Either add to essential category or use manual override
```python
# Option 1: Add to essential
TASK_COLUMNS["essential"].append("your_column")

# Option 2: Manual override
sql, params = StoredProcedures.query_tasks(
    ...,
    columns=["task_title", "your_column", ...]
)
```

### Issue: Column order wrong

**Solution:** Columns are ordered by category (essential → context → effort → metadata → dates)
To change order, modify the ordering logic in `select_columns()`.

---

## Related Files

- `agents/column_selector.py` - Column selection logic
- `agents/stored_procedures.py` - SQL generation with dynamic columns
- `agents/query_wrappers.py` - Query execution
- `agents/analysis_template.py` - LLM integration

---

## Summary

| Feature | Before | After |
|---------|--------|-------|
| Columns shown | 24+ (all) | 7-11 (relevant) |
| Selection method | Static | Dynamic |
| Context awareness | No | Yes |
| Keyword detection | No | Yes |
| Override option | No | Yes |

**Dynamic column selection makes queries cleaner, faster, and more relevant!** 🎯

---

**Last Updated:** 2025-01-30
**Version:** 1.0.0
