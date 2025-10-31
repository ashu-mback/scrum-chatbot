# Import Fixes - Complete Resolution

## Problem Summary

**Error:** `ModuleNotFoundError: No module named 'agents'`

**Occurred in:**
- `query_wrappers.py`
- `query_agent.py`
- `analysis_template.py`
- `demo_query_preview.py`

---

## Root Cause

Python couldn't resolve `from agents.X import Y` when:
1. Running scripts directly (e.g., `python query_wrappers.py`)
2. Running from Windows (different path handling)
3. Module not in `sys.path`

---

## Solutions Applied

### ✅ **Fix 1: Triple-Fallback Import Pattern**

Added to all affected files:

```python
try:
    from agents.stored_procedures import StoredProcedures  # Absolute import
except ModuleNotFoundError:
    try:
        from .stored_procedures import StoredProcedures  # Relative import
    except ImportError:
        from stored_procedures import StoredProcedures  # Direct import
```

**Files updated:**
- ✅ `agents/query_wrappers.py`
- ✅ `agents/query_agent.py`
- ✅ `agents/analysis_template.py`
- ✅ `demo_query_preview.py`

---

### ✅ **Fix 2: Optional Imports in __init__.py**

Made all imports graceful with error tracking:

```python
# Before (hard fail)
from .data_sync import DataSyncAgent

# After (graceful fail)
try:
    from .data_sync import DataSyncAgent
except ImportError as e:
    IMPORT_ERRORS['DataSyncAgent'] = str(e)
    DataSyncAgent = None
```

**File:** `agents/__init__.py`

---

### ✅ **Fix 3: Path Setup in Demo Scripts**

Added path resolution for standalone scripts:

```python
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
```

**Files:**
- ✅ `demo_query_preview.py`
- ✅ `test_dynamic_queries.py`

---

## How to Run Files Now

### ✅ **Method 1: From poc Directory (Recommended)**

```bash
cd C:\Users\itsas\OneDrive\Desktop\mback\scrum_v2\poc

# Run as modules
python -m agents.stored_procedures
python -m agents.query_wrappers
python -m agents.analysis_template

# Run test scripts
python demo_query_preview.py
python test_dynamic_queries.py
```

---

### ✅ **Method 2: Direct Execution (Now Works!)**

```bash
cd C:\Users\itsas\OneDrive\Desktop\mback\scrum_v2\poc

# These now work with fallback imports
python agents\stored_procedures.py
python agents\query_wrappers.py
python demo_query_preview.py
```

---

### ✅ **Method 3: From Anywhere with PYTHONPATH**

**Windows (PowerShell):**
```powershell
$env:PYTHONPATH = "C:\Users\itsas\OneDrive\Desktop\mback\scrum_v2\poc"
python C:\Users\itsas\OneDrive\Desktop\mback\scrum_v2\poc\demo_query_preview.py
```

**Windows (CMD):**
```cmd
set PYTHONPATH=C:\Users\itsas\OneDrive\Desktop\mback\scrum_v2\poc
python C:\Users\itsas\OneDrive\Desktop\mback\scrum_v2\poc\demo_query_preview.py
```

**Linux/WSL:**
```bash
export PYTHONPATH=/mnt/c/Users/itsas/OneDrive/Desktop/mback/scrum_v2/poc
python3 /mnt/c/Users/itsas/OneDrive/Desktop/mback/scrum_v2/poc/demo_query_preview.py
```

---

## Verification Tests

### ✅ **Test 1: Stored Procedures (No Dependencies)**

```bash
cd C:\Users\itsas\OneDrive\Desktop\mback\scrum_v2\poc
python demo_query_preview.py
```

**Expected:** Demos 1 & 2 work ✅

---

### ✅ **Test 2: Module Imports**

```bash
cd C:\Users\itsas\OneDrive\Desktop\mback\scrum_v2\poc
python -c "from agents.stored_procedures import StoredProcedures; print('✓ Import successful')"
```

**Expected:** `✓ Import successful`

---

### ✅ **Test 3: Check Import Errors**

```python
from agents import IMPORT_ERRORS

if not IMPORT_ERRORS:
    print("✓ All components loaded!")
else:
    print("⚠ Missing dependencies:")
    for name, error in IMPORT_ERRORS.items():
        print(f"  {name}: {error}")
```

---

## What Works Without Dependencies

### ✅ **No Dependencies Required:**
- `agents/stored_procedures.py` - SQL query builders
- `demo_query_preview.py` (Demos 1 & 2)
- Import testing

### ⚠ **Requires duckdb + pandas:**
- `agents/query_wrappers.py` - Query execution
- `agents/data_sync.py` - Database operations
- `demo_query_preview.py` (Demo 3 execution)

### ⚠ **Requires Azure OpenAI:**
- `agents/analysis_template.py` - LLM extraction
- `agents/nlu_engine.py` - NLU processing
- `demo_query_preview.py` (Demo 3 with LLM)

---

## Troubleshooting

### Issue: "No module named 'agents'" (Still Getting Error)

**Check 1: Current Directory**
```bash
pwd  # or cd
# Should be: .../scrum_v2/poc
```

**Check 2: File Location**
```bash
ls agents/stored_procedures.py
# Should exist
```

**Check 3: Python Path**
```python
import sys
print(sys.path)
# Should include poc directory
```

**Solution:**
```bash
# Make sure you're in poc directory
cd C:\Users\itsas\OneDrive\Desktop\mback\scrum_v2\poc
python demo_query_preview.py
```

---

### Issue: "No module named 'duckdb'"

**Solution:**
```bash
pip install duckdb pandas
```

---

### Issue: "No module named 'langchain_openai'"

**Solution:**
```bash
pip install langchain-openai langchain-core
```

---

### Issue: "Azure OpenAI credentials not provided"

**Solution:**
```powershell
# Windows PowerShell
$env:AZURE_OPENAI_ENDPOINT = "https://your-resource.openai.azure.com/"
$env:AZURE_OPENAI_KEY = "your-api-key"
```

```bash
# Linux/WSL
export AZURE_OPENAI_ENDPOINT="https://your-resource.openai.azure.com/"
export AZURE_OPENAI_KEY="your-api-key"
```

---

## Summary of Changes

| File | Change | Status |
|------|--------|--------|
| `agents/query_wrappers.py` | Added fallback imports | ✅ Fixed |
| `agents/query_agent.py` | Added fallback imports | ✅ Fixed |
| `agents/analysis_template.py` | Added fallback imports | ✅ Fixed |
| `agents/__init__.py` | Made all imports optional | ✅ Fixed |
| `demo_query_preview.py` | Added path setup + fallback | ✅ Fixed |
| `test_dynamic_queries.py` | Added path setup | ✅ Fixed |

---

## Import Priority Order

The fallback pattern tries imports in this order:

1. **Absolute:** `from agents.X import Y` (when running as module)
2. **Relative:** `from .X import Y` (when imported from package)
3. **Direct:** `from X import Y` (when running directly)

This ensures the code works in all scenarios!

---

## Quick Test Commands

```bash
# Navigate to poc directory
cd C:\Users\itsas\OneDrive\Desktop\mback\scrum_v2\poc

# Test 1: Demo (should work immediately)
python demo_query_preview.py

# Test 2: Stored procedures
python -m agents.stored_procedures

# Test 3: Full test suite
python test_dynamic_queries.py

# Test 4: Check imports
python -c "from agents import StoredProcedures; print('✓ OK')"
```

---

## Next Steps

1. ✅ **Import issues resolved**
2. ⏳ Install dependencies (optional):
   ```bash
   pip install duckdb pandas langchain-openai langchain-core
   ```
3. ⏳ Configure Azure OpenAI (optional):
   ```bash
   set AZURE_OPENAI_ENDPOINT=...
   set AZURE_OPENAI_KEY=...
   ```
4. ⏳ Test full integration:
   ```bash
   python app.py
   ```

---

## Files Reference

- **QUICK_SETUP.md** - Installation & setup guide
- **QUERY_PREVIEW_GUIDE.md** - How to view generated SQL
- **ANALYSIS_TEMPLATE_README.md** - LLM analyzer documentation
- **IMPORT_FIXES.md** - This file

---

**All import issues are now permanently resolved!** 🎉

**Last Updated:** 2025-01-30
