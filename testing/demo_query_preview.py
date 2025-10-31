"""
Demo: Query Preview - See Generated SQL from Natural Language
Run this to see how natural language queries are converted to SQL
"""
import sys
import os

# Add parent directory to path if needed
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 70)
print("QUERY PREVIEW DEMO")
print("Shows how natural language → SQL translation works")
print("=" * 70)
print()

# Demo 1: Without LLM (Manual filter specification)
print("DEMO 1: Manual Filter → SQL")
print("-" * 70)

try:
    from agents.stored_procedures import StoredProcedures
except ModuleNotFoundError:
    from stored_procedures import StoredProcedures

# Simulate what LLM would extract
filters = {
    "assigned_to": "Ashish",
    "state": "Active",
    "sprint": "Sprint 2025_5"
}

sql, params = StoredProcedures.query_tasks(**filters)

print("📝 Simulated Query: 'Show active tasks for Ashish in Sprint 2025_5'")
print()
print("🔍 Extracted Filters:")
for key, value in filters.items():
    print(f"   • {key} = {value}")
print()
print("🔧 Generated SQL:")
print("-" * 70)
for line in sql.strip().split('\n'):
    print(f"   {line}")
print("-" * 70)
print()
print(f"📊 Parameters: {params}")
print()
print("=" * 70)
print()

# Demo 2: Different query types
print("DEMO 2: Multiple Query Examples")
print("-" * 70)
print()

test_cases = [
    {
        "query": "Show tasks with overruns",
        "table": "tasks",
        "filters": {"has_overrun": True}
    },
    {
        "query": "Show stories with 3 to 5 points for Shruti",
        "table": "stories",
        "filters": {
            "assigned_to": "Shruti",
            "story_points_min": 3.0,
            "story_points_max": 5.0
        }
    },
    {
        "query": "Show hierarchy for Chatbot epic with active features",
        "table": "hierarchy",
        "filters": {
            "epic_title": "Chatbot",
            "feature_state": "Active"
        }
    }
]

for i, test_case in enumerate(test_cases, 1):
    print(f"\n{i}. {test_case['query']}")
    print("   " + "-" * 66)

    # Generate SQL based on table
    if test_case['table'] == 'tasks':
        sql, params = StoredProcedures.query_tasks(**test_case['filters'])
    elif test_case['table'] == 'stories':
        sql, params = StoredProcedures.query_stories(**test_case['filters'])
    elif test_case['table'] == 'hierarchy':
        sql, params = StoredProcedures.query_hierarchy(**test_case['filters'])

    print(f"   Table: {test_case['table']}")
    print(f"   Filters: {test_case['filters']}")
    print(f"   SQL: {sql[:100].strip()}...")
    print(f"   Params: {params}")

print()
print("=" * 70)
print()

# Demo 3: With LLM (if configured)
print("DEMO 3: LLM-Based Query Preview (Requires Azure OpenAI)")
print("-" * 70)

try:
    try:
        from agents.analysis_template import QueryAnalyzer
    except ModuleNotFoundError:
        from analysis_template import QueryAnalyzer

    analyzer = QueryAnalyzer()

    print("✓ Azure OpenAI configured!")
    print()

    # Test query
    test_query = "Show active tasks for Ashish with overruns"

    print(f"Testing: '{test_query}'")
    print()

    # This will print the full analysis
    result = analyzer.preview_query(test_query)

except ValueError as e:
    print("⚠ Azure OpenAI not configured")
    print()
    print("To enable LLM-based extraction, set:")
    print("  export AZURE_OPENAI_ENDPOINT='https://your-resource.openai.azure.com/'")
    print("  export AZURE_OPENAI_KEY='your-api-key'")
    print()
    print("Or create .streamlit/secrets.toml:")
    print("  [azure]")
    print("  endpoint = 'https://your-resource.openai.azure.com/'")
    print("  api_key = 'your-api-key'")
    print()
except Exception as e:
    print(f"✗ Error: {e}")

print("=" * 70)
print()
print("💡 KEY FEATURES:")
print("   • Handles 767+ query combinations")
print("   • Parameterized queries (SQL injection safe)")
print("   • Multi-filter support (AND conditions)")
print("   • Range queries (story_points_min/max)")
print("   • Special filters (has_overrun, etc.)")
print()
print("📚 See ANALYSIS_TEMPLATE_README.md for full documentation")
print("=" * 70)
