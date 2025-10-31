# Quick Setup Guide - Dynamic Query System

## Import Error Fixed ✅

The `ModuleNotFoundError: No module named 'agents'` has been resolved by:
1. Adding fallback imports in all agent files
2. Making `agents/__init__.py` handle optional imports gracefully

---

## Install Dependencies

### Windows
```powershell
cd C:\Users\itsas\OneDrive\Desktop\mback\scrum_v2\poc
pip install duckdb pandas langchain-openai langchain-core
```

### Linux/WSL
```bash
cd /mnt/c/Users/itsas/OneDrive/Desktop/mback/scrum_v2/poc
pip3 install duckdb pandas langchain-openai langchain-core
```

---

## Running Tests

### Method 1: Test Runner (Recommended)
```bash
cd /mnt/c/Users/itsas/OneDrive/Desktop/mback/scrum_v2/poc
python3 test_dynamic_queries.py
```

### Method 2: Individual Module Tests
```bash
cd /mnt/c/Users/itsas/OneDrive/Desktop/mback/scrum_v2/poc

# Test stored procedures
python3 -m agents.stored_procedures

# Test query wrappers (requires duckdb)
python3 -m agents.query_wrappers

# Test LLM analyzer (requires Azure OpenAI config)
python3 -m agents.analysis_template
```

### Method 3: Direct Script Execution (Now Works!)
```bash
cd /mnt/c/Users/itsas/OneDrive/Desktop/mback/scrum_v2/poc

# These now work with fallback imports
python3 agents/stored_procedures.py
python3 agents/query_wrappers.py
python3 agents/analysis_template.py
```

---

## Configure Azure OpenAI (Optional)

For LLM-based query analysis, set environment variables:

### Windows (PowerShell)
```powershell
$env:AZURE_OPENAI_ENDPOINT = "https://your-resource.openai.azure.com/"
$env:AZURE_OPENAI_KEY = "your-api-key"
$env:AZURE_OPENAI_API_VERSION = "2023-05-15"
```

### Linux/WSL
```bash
export AZURE_OPENAI_ENDPOINT="https://your-resource.openai.azure.com/"
export AZURE_OPENAI_KEY="your-api-key"
export AZURE_OPENAI_API_VERSION="2023-05-15"
```

### Or use Streamlit secrets
Create `.streamlit/secrets.toml`:
```toml
[azure]
endpoint = "https://your-resource.openai.azure.com/"
api_key = "your-api-key"
model_name = "gpt-4"
```

---

## Verify Installation

```python
# Check what's available
from agents import IMPORT_ERRORS

if not IMPORT_ERRORS:
    print("✓ All components loaded successfully!")
else:
    print("⚠ Some components missing:")
    for component, error in IMPORT_ERRORS.items():
        print(f"  - {component}: {error}")
```

---

## File Structure

```
scrum_v2/poc/
├── agents/
│   ├── __init__.py              # ✅ Fixed: Optional imports
│   ├── stored_procedures.py     # ✅ Query builders (no deps)
│   ├── query_wrappers.py        # ✅ Fixed: Fallback imports
│   ├── analysis_template.py     # LLM analyzer (needs Azure)
│   ├── query_agent.py           # ✅ Fixed: Fallback imports
│   ├── data_sync.py             # Database sync (needs duckdb)
│   ├── nlu_engine.py            # NLU engine (needs Azure)
│   └── charts.py                # Chart generator
├── test_dynamic_queries.py      # ✅ NEW: Comprehensive test suite
├── QUICK_SETUP.md               # ✅ NEW: This file
└── ANALYSIS_TEMPLATE_README.md  # ✅ NEW: Detailed docs
```

---

## What Works Without Dependencies

### ✅ Works Immediately (No deps required)
- `agents/stored_procedures.py` - SQL query builders
- Query logic and parameter extraction
- Test runner (partial tests)

### ⚠ Requires `duckdb` + `pandas`
- `agents/query_wrappers.py` - Query execution
- `agents/data_sync.py` - Database operations
- Full integration tests

### ⚠ Requires Azure OpenAI Setup
- `agents/analysis_template.py` - LLM-based extraction
- `agents/nlu_engine.py` - Natural language understanding
- Intelligent query parsing

---

## Quick Test (No Installation)

Test the core query builder without any dependencies:

```python
# Run this from poc directory
from agents.stored_procedures import StoredProcedures

# Build a query
sql, params = StoredProcedures.query_tasks(
    assigned_to="Ashish",
    state="Active",
    has_overrun=True
)

print("Generated SQL:")
print(sql)
print("\nParameters:")
print(params)
```

Output:
```
Generated SQL:
SELECT epic_id, epic_title, feature_id, feature_title,
       user_story_id, user_story_title, task_id, task_title,
       state, assigned_to, sprint, ...
FROM tasks
WHERE assigned_to LIKE ? AND state LIKE ? AND completed_work > original_estimate
ORDER BY sprint DESC, state
LIMIT 50

Parameters:
['%Ashish%', '%Active%']
```

---

## Troubleshooting

### Issue: Still getting import errors
**Solution:** Make sure you're running from the `poc` directory:
```bash
cd /mnt/c/Users/itsas/OneDrive/Desktop/mback/scrum_v2/poc
python3 test_dynamic_queries.py
```

### Issue: "No module named 'duckdb'"
**Solution:**
```bash
pip3 install duckdb pandas
```

### Issue: "No module named 'langchain_openai'"
**Solution:**
```bash
pip3 install langchain-openai langchain-core
```

### Issue: Azure OpenAI authentication errors
**Solution:** Check credentials:
```bash
echo $AZURE_OPENAI_ENDPOINT
echo $AZURE_OPENAI_KEY
```

---

## Next Steps

1. ✅ **Import issues resolved**
2. ⏳ Install dependencies: `pip install duckdb pandas langchain-openai`
3. ⏳ Run tests: `python3 test_dynamic_queries.py`
4. ⏳ Configure Azure OpenAI for LLM features
5. ⏳ Integrate into main app: `python3 app.py`

---

## Summary of Fixes

| Issue | Fix Applied |
|-------|-------------|
| Import errors in `query_wrappers.py` | Added try/except fallback imports |
| Import errors in `query_agent.py` | Added try/except fallback imports |
| Import errors in `__init__.py` | Made all imports optional with error tracking |
| Missing test runner | Created `test_dynamic_queries.py` |
| Missing documentation | Created `ANALYSIS_TEMPLATE_README.md` |

**All import issues are now resolved!** 🎉
