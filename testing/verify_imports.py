"""
Import Verification Script
Tests all import patterns to ensure they work correctly
"""
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 70)
print("IMPORT VERIFICATION TEST")
print("=" * 70)
print()

results = []

# Test 1: StoredProcedures
print("Test 1: StoredProcedures")
print("-" * 70)
try:
    from agents.stored_procedures import StoredProcedures
    sql, params = StoredProcedures.query_tasks(assigned_to="Test")
    print("✅ PASS: StoredProcedures imported and working")
    print(f"   Generated SQL: {sql[:50]}...")
    results.append(("StoredProcedures", True, None))
except Exception as e:
    print(f"❌ FAIL: {e}")
    results.append(("StoredProcedures", False, str(e)))
print()

# Test 2: QueryWrappers (may fail without duckdb)
print("Test 2: QueryWrappers")
print("-" * 70)
try:
    from agents.query_wrappers import QueryWrappers
    print("✅ PASS: QueryWrappers imported")
    results.append(("QueryWrappers", True, None))
except Exception as e:
    print(f"⚠️  SKIP: {e}")
    print("   Install: pip install duckdb pandas")
    results.append(("QueryWrappers", False, str(e)))
print()

# Test 3: QueryAnalyzer (may fail without langchain)
print("Test 3: QueryAnalyzer")
print("-" * 70)
try:
    from agents.analysis_template import QueryAnalyzer
    print("✅ PASS: QueryAnalyzer imported")
    results.append(("QueryAnalyzer", True, None))
except Exception as e:
    print(f"⚠️  SKIP: {e}")
    print("   Install: pip install langchain-openai langchain-core")
    results.append(("QueryAnalyzer", False, str(e)))
print()

# Test 4: QueryAgent (may fail without dependencies)
print("Test 4: QueryAgent")
print("-" * 70)
try:
    from agents.query_agent import QueryAgent
    print("✅ PASS: QueryAgent imported")
    results.append(("QueryAgent", True, None))
except Exception as e:
    print(f"⚠️  SKIP: {e}")
    results.append(("QueryAgent", False, str(e)))
print()

# Test 5: Module-level imports
print("Test 5: Package-level imports")
print("-" * 70)
try:
    from agents import IMPORT_ERRORS
    if not IMPORT_ERRORS:
        print("✅ PASS: All agents components loaded")
        results.append(("Package imports", True, None))
    else:
        print("⚠️  PARTIAL: Some components missing:")
        for name, error in IMPORT_ERRORS.items():
            print(f"   - {name}: {error[:60]}...")
        results.append(("Package imports", False, "Some components missing"))
except Exception as e:
    print(f"❌ FAIL: {e}")
    results.append(("Package imports", False, str(e)))
print()

# Test 6: Direct import (fallback pattern)
print("Test 6: Direct import fallback")
print("-" * 70)
try:
    # This tests the direct import fallback
    exec("from stored_procedures import StoredProcedures as SP")
    print("✅ PASS: Direct import fallback works")
    results.append(("Direct import", True, None))
except Exception as e:
    print(f"⚠️  INFO: {e}")
    print("   This is OK - direct imports work when in agents/ directory")
    results.append(("Direct import", False, str(e)))
print()

# Summary
print("=" * 70)
print("SUMMARY")
print("=" * 70)
print()

passed = sum(1 for _, success, _ in results if success)
total = len(results)

print(f"Tests Passed: {passed}/{total}")
print()

print("Status by Component:")
for name, success, error in results:
    status = "✅ PASS" if success else "⚠️  SKIP/FAIL"
    print(f"  {status}  {name}")
    if error and "No module named" in error:
        # Extract missing module name
        if "duckdb" in error:
            print(f"         → Install: pip install duckdb pandas")
        elif "langchain" in error:
            print(f"         → Install: pip install langchain-openai langchain-core")

print()
print("=" * 70)
print("NEXT STEPS")
print("=" * 70)
print()

if passed == total:
    print("🎉 All imports working! System is ready.")
    print()
    print("Try these commands:")
    print("  python demo_query_preview.py")
    print("  python test_dynamic_queries.py")
else:
    print("📦 Install missing dependencies to enable all features:")
    print()

    if any("duckdb" in str(e) for _, _, e in results if e):
        print("  For database operations:")
        print("    pip install duckdb pandas")
        print()

    if any("langchain" in str(e) for _, _, e in results if e):
        print("  For LLM-based extraction:")
        print("    pip install langchain-openai langchain-core")
        print()

    print("  Even without dependencies, you can still:")
    print("    python demo_query_preview.py  # Demos 1 & 2 work")
    print("    python -m agents.stored_procedures")

print()
print("=" * 70)
