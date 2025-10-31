"""
Test Runner for Dynamic Query System
Run this from the poc directory: python test_dynamic_queries.py
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 70)
print("DYNAMIC QUERY SYSTEM - TEST SUITE")
print("=" * 70)
print()

# Test 1: Stored Procedures
print("TEST 1: Stored Procedures")
print("-" * 70)
try:
    from agents.stored_procedures import StoredProcedures

    # Test hierarchy query
    sql, params = StoredProcedures.query_hierarchy(
        epic_title="Chatbot",
        story_state="Active"
    )
    print("✓ Hierarchy query built successfully")
    print(f"  SQL preview: {sql[:80]}...")
    print(f"  Params: {params}")
    print()

    # Test stories query with range
    sql, params = StoredProcedures.query_stories(
        assigned_to="Ashish",
        story_points_min=3.0,
        story_points_max=8.0
    )
    print("✓ Stories query built successfully")
    print(f"  SQL preview: {sql[:80]}...")
    print(f"  Params: {params}")
    print()

    # Test tasks query with overrun
    sql, params = StoredProcedures.query_tasks(
        assigned_to="Ashish",
        has_overrun=True
    )
    print("✓ Tasks query built successfully")
    print(f"  SQL preview: {sql[:80]}...")
    print(f"  Params: {params}")
    print()

except Exception as e:
    print(f"✗ Stored Procedures test failed: {e}")
    import traceback
    traceback.print_exc()

print()

# Test 2: Query Wrappers
print("TEST 2: Query Wrappers (with mock database)")
print("-" * 70)
try:
    import duckdb
    from agents.query_wrappers import QueryWrappers

    # Create mock database
    conn = duckdb.connect(":memory:")

    # Create sample tables
    conn.execute("""
        CREATE TABLE hierarchy (
            epic_id TEXT, epic_title TEXT, epic_state TEXT,
            feature_id TEXT, feature_title TEXT, feature_state TEXT,
            story_id TEXT, story_title TEXT, story_state TEXT,
            story_assigned_to TEXT, area_path TEXT, iteration_path TEXT, story_url TEXT
        )
    """)

    conn.execute("""
        INSERT INTO hierarchy VALUES
        ('E1', 'Chatbot- Automated', 'New', 'F1', 'Feature - Automated', 'Active',
         'S1', 'Implement chatbot NLP', 'Active', 'Anand, Ashish', 'Product', 'Sprint 2025_5', 'http://example.com/S1')
    """)

    wrappers = QueryWrappers(conn)

    # Test hierarchy query
    result = wrappers.query_hierarchy_wrapper({
        'epic_title': 'Chatbot',
        'story_state': 'Active'
    })
    print("✓ Hierarchy wrapper executed successfully")
    print(f"  {result['message']}")
    print(f"  Filters applied: {result['filter_count']}")
    print()

    # Test generic query
    result = wrappers.query_generic('hierarchy', {'epic_title': 'Chatbot'})
    print("✓ Generic query wrapper executed successfully")
    print(f"  {result['message']}")
    print()

    conn.close()

except ImportError as e:
    print(f"⚠ Skipping Query Wrappers test: {e}")
    print("  Install duckdb: pip install duckdb")
except Exception as e:
    print(f"✗ Query Wrappers test failed: {e}")
    import traceback
    traceback.print_exc()

print()

# Test 3: Analysis Template (LLM-based)
print("TEST 3: Analysis Template (Query Analyzer)")
print("-" * 70)
try:
    from agents.analysis_template import QueryAnalyzer

    # Try to initialize
    analyzer = QueryAnalyzer()
    print("✓ QueryAnalyzer initialized successfully")

    # Test with SQL preview
    test_queries = [
        "Show active tasks for Ashish in Sprint 2025_5",
        "Show stories with high risk"
    ]

    print("\n🔍 Testing Query Preview (LLM → SQL):")
    print()

    for query in test_queries:
        try:
            # This will print the full query preview
            result = analyzer.preview_query(query)
        except Exception as e:
            print(f"  ⚠ Preview failed for '{query}': {e}")

    print()

except ValueError as e:
    print(f"⚠ Skipping Analysis Template test: {e}")
    print("  Configure Azure OpenAI credentials:")
    print("    export AZURE_OPENAI_ENDPOINT='...'")
    print("    export AZURE_OPENAI_KEY='...'")
except Exception as e:
    print(f"✗ Analysis Template test failed: {e}")
    import traceback
    traceback.print_exc()

print()

# Summary
print("=" * 70)
print("TEST SUITE COMPLETE")
print("=" * 70)
print()
print("Next steps:")
print("  1. Ensure all dependencies installed: pip install -r requirements.txt")
print("  2. Configure Azure OpenAI for LLM-based extraction")
print("  3. Run app.py to test full integration")
print()
