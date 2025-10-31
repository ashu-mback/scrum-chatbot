"""
Analysis Template - LLM-based Query Analyzer
Extracts filter parameters from natural language queries
"""
from langchain_openai import AzureChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from typing import Dict, Optional, Any
import json
import os

# Try to import Streamlit for secrets (optional)
try:
    import streamlit as st
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False

# Import StoredProcedures with fallback
try:
    from agents.stored_procedures import StoredProcedures
except ModuleNotFoundError:
    try:
        from .stored_procedures import StoredProcedures
    except ImportError:
        from stored_procedures import StoredProcedures


class QueryAnalyzer:
    """
    LLM-based query analyzer that extracts filter parameters from natural language.
    Maps user queries to table-specific filter dictionaries.
    """

    def __init__(
        self,
        azure_endpoint: Optional[str] = None,
        api_key: Optional[str] = None,
        api_version: str = "2023-05-15",
        model_name: str = "gpt-4"
    ):
        """
        Initialize QueryAnalyzer with Azure OpenAI.

        Args:
            azure_endpoint: Azure OpenAI endpoint URL
            api_key: Azure OpenAI API key
            api_version: API version
            model_name: Model to use (default: gpt-4)
        """
        # Try Streamlit secrets first, then env vars
        if not azure_endpoint and HAS_STREAMLIT and hasattr(st, 'secrets'):
            try:
                azure_endpoint = st.secrets.get("azure", {}).get("endpoint")
            except:
                pass

        if not api_key and HAS_STREAMLIT and hasattr(st, 'secrets'):
            try:
                api_key = st.secrets.get("azure", {}).get("api_key")
            except:
                pass

        if not model_name and HAS_STREAMLIT and hasattr(st, 'secrets'):
            try:
                model_name = st.secrets.get("azure", {}).get("model_name", "gpt-4")
            except:
                pass

        # Fall back to environment variables
        azure_endpoint = azure_endpoint or os.getenv("AZURE_OPENAI_ENDPOINT")
        api_key = api_key or os.getenv("AZURE_OPENAI_KEY")
        api_version = os.getenv("AZURE_OPENAI_API_VERSION", api_version)

        if not azure_endpoint or not api_key:
            raise ValueError(
                "Azure OpenAI credentials not provided. "
                "Set AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_KEY environment variables."
            )

        try:
            self.llm = AzureChatOpenAI(
                azure_endpoint=azure_endpoint,
                api_key=api_key,
                api_version=api_version,
                model_name=model_name,
                temperature=0
            )
            self.enabled = True
        except Exception as e:
            print(f"Failed to initialize Azure OpenAI: {str(e)}")
            self.enabled = False
            raise

    def extract_filter_params(self, user_input: str) -> Dict[str, Any]:
        """
        Extract filter parameters from natural language query.

        Args:
            user_input: User's natural language query

        Returns:
            Dictionary with:
                - table: Target table name ("hierarchy", "stories", or "tasks")
                - filters: Dictionary of filter_name -> value
                - metadata: Additional extraction metadata
        """
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", """You are an AI assistant that extracts structured query parameters from natural language.

**Available Tables and Their Filterable Columns:**

1. **HIERARCHY Table** (8 filters):
   - epic_title (text: Epic title, e.g., "Chatbot", "Finance")
   - epic_state (text: Epic state - "New", "Active", "Closed")
   - feature_title (text: Feature title)
   - feature_state (text: Feature state - "New", "Active", "Closed")
   - story_title (text: Story title)
   - story_state (text: Story state - "New", "Active", "Closed")
   - story_assigned_to (text: Person name, e.g., "Ashish", "Shruti")
   - story_url (text: Story URL)

2. **STORIES Table** (12 filters):
   - title (text: Story title)
   - state (text: State - "New", "Active", "Closed")
   - assigned_to (text: Person name)
   - sprint (text: Sprint name, e.g., "Sprint 2025_5")
   - story_points (float: Exact points, e.g., 5.0)
   - story_points_min (float: Minimum points for range)
   - story_points_max (float: Maximum points for range)
   - priority (text: Priority - "1", "2")
   - original_estimate (float: Hours)
   - remaining_work (float: Hours)
   - completed_work (float: Hours)
   - tags (text: Tags, e.g., "AI", "Backend")
   - risk (text: Risk level - "High", "Medium", "Low")
   - value_area (text: Value area - "Business", "Technical")

3. **TASKS Table** (13 filters):
   - epic_title (text: Epic title)
   - feature_title (text: Feature title)
   - user_story_title (text: User story title)
   - task_title (text: Task title)
   - state (text: State - "New", "Active", "Closed")
   - assigned_to (text: Person name)
   - sprint (text: Sprint name)
   - original_estimate (float: Hours)
   - remaining_work (float: Hours)
   - completed_work (float: Hours)
   - priority (text: Priority - "2")
   - activity (text: Activity type - "Development")
   - tags (text: Tags)
   - has_overrun (bool: True if task has time overrun)

**State Mapping (Handle Synonyms):**
- "in progress", "active", "ongoing" → "Active"
- "completed", "closed", "done", "finished" → "Closed"
- "new", "to do", "todo", "not started" → "New"

**Special Queries:**
- "overrun", "over budget", "behind schedule" → has_overrun: true (for tasks)
- "high risk", "at risk" → risk: "High" (for stories)
- "velocity" → Query stories grouped by sprint
- Story points ranges: "3 to 5 points" → story_points_min: 3, story_points_max: 5

**Table Detection Logic:**
- Mention of "hierarchy", "epic + feature + story" → hierarchy table
- Mention of "story", "stories", "user story", "risk", "story points" → stories table
- Mention of "task", "tasks", "overrun" → tasks table
- Default to tasks if ambiguous

**Examples:**

Query: "Show active tasks for Ashish in Sprint 2025_5"
→ {{"table": "tasks", "filters": {{"state": "Active", "assigned_to": "Ashish", "sprint": "Sprint 2025_5"}}}}

Query: "Show all stories with high risk"
→ {{"table": "stories", "filters": {{"risk": "High"}}}}

Query: "Show tasks with overruns"
→ {{"table": "tasks", "filters": {{"has_overrun": true}}}}

Query: "Show hierarchy for Chatbot epic"
→ {{"table": "hierarchy", "filters": {{"epic_title": "Chatbot"}}}}

Query: "Show stories with 3 to 5 points assigned to Shruti"
→ {{"table": "stories", "filters": {{"story_points_min": 3.0, "story_points_max": 5.0, "assigned_to": "Shruti"}}}}

Query: "Show all closed stories in Sprint 2025_4"
→ {{"table": "stories", "filters": {{"state": "Closed", "sprint": "Sprint 2025_4"}}}}

Query: "Show tasks for Finance feature"
→ {{"table": "tasks", "filters": {{"feature_title": "Finance"}}}}

**Output Format:**
Respond ONLY with a valid JSON object:
{{
    "table": "hierarchy|stories|tasks",
    "filters": {{
        "filter_name1": "value1 or null",
        "filter_name2": "value2 or null"
    }}
}}

IMPORTANT: Only include filters that are mentioned in the query. Omit filters that are not mentioned (do not set them to null explicitly)."""),
            ("user", "{input}")
        ])

        try:
            chain = prompt_template | self.llm
            response = chain.invoke({"input": user_input})

            content = response.content.strip()

            # Remove markdown code blocks if present
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]

            content = content.strip()

            # Parse JSON
            result = json.loads(content)

            # Convert null strings to None
            filters = result.get("filters", {})
            for key in filters:
                if filters[key] in ["null", "None", ""]:
                    filters[key] = None

            return {
                "table": result.get("table", "tasks"),
                "filters": filters,
                "metadata": {
                    "raw_query": user_input,
                    "extracted": True
                }
            }

        except Exception as e:
            print(f"Error extracting filter parameters: {str(e)}")
            return {
                "table": "tasks",
                "filters": {},
                "metadata": {
                    "raw_query": user_input,
                    "extracted": False,
                    "error": str(e)
                }
            }

    def analyze_and_execute(self, user_input: str, query_wrappers, verbose=True) -> Dict:
        """
        Complete flow: Extract filters → Execute query → Return results.

        Args:
            user_input: User's natural language query
            query_wrappers: QueryWrappers instance with DB connection
            verbose: If True, print extraction details and generated SQL

        Returns:
            Query results dictionary
        """
        # Extract filter parameters
        extraction_result = self.extract_filter_params(user_input)

        table = extraction_result["table"]
        filters = extraction_result["filters"]

        if verbose:
            print("=" * 70)
            print("QUERY ANALYSIS & EXECUTION")
            print("=" * 70)
            print(f"\n📝 Original Query:")
            print(f"   {user_input}")
            print(f"\n🎯 Detected Table: {table}")
            print(f"\n🔍 Extracted Filters:")
            if filters:
                for key, value in filters.items():
                    print(f"   • {key}: {value}")
            else:
                print("   (No filters extracted)")
            print()

        # Execute query using wrapper (pass user_input for column selection)
        result = query_wrappers.query_generic(table, filters, user_input)

        if verbose and result.get('sql'):
            print(f"🔧 Generated SQL Query:")
            print("-" * 70)
            sql_lines = result['sql'].strip().split('\n')
            for line in sql_lines:
                print(f"   {line}")
            print("-" * 70)
            print(f"\n📊 Parameters: {result.get('params', [])}")
            print(f"\n✅ Result: {result.get('message', 'No message')}")
            print("=" * 70)
            print()

        # Add extraction metadata
        result["extraction"] = extraction_result["metadata"]

        return result

    def preview_query(self, user_input: str) -> Dict:
        """
        Preview what SQL query would be generated without executing it.

        Args:
            user_input: User's natural language query

        Returns:
            Dict with table, filters, and SQL preview
        """
        # Extract filter parameters
        extraction_result = self.extract_filter_params(user_input)

        table = extraction_result["table"]
        filters = extraction_result["filters"]

        # Generate SQL without executing
        sql = None
        params = []

        try:
            if table == "hierarchy":
                sql, params = StoredProcedures.query_hierarchy(**filters)
            elif table == "stories":
                sql, params = StoredProcedures.query_stories(**filters)
            elif table == "tasks":
                sql, params = StoredProcedures.query_tasks(**filters)
        except Exception as e:
            sql = f"Error generating SQL: {e}"

        # Print preview
        print("=" * 70)
        print("SQL QUERY PREVIEW")
        print("=" * 70)
        print(f"\n📝 Original Query:")
        print(f"   {user_input}")
        print(f"\n🎯 Target Table: {table}")
        print(f"\n🔍 Extracted Filters:")
        if filters:
            for key, value in filters.items():
                print(f"   • {key} = {value}")
        else:
            print("   (No filters)")

        print(f"\n🔧 Generated SQL:")
        print("-" * 70)
        if sql:
            for line in sql.strip().split('\n'):
                print(f"   {line}")
        print("-" * 70)
        print(f"\n📊 Parameters: {params}")
        print("=" * 70)
        print()

        return {
            "table": table,
            "filters": filters,
            "sql": sql,
            "params": params,
            "extraction": extraction_result["metadata"]
        }


# Test functions
if __name__ == "__main__":
    try:
        print("=" * 70)
        print("QueryAnalyzer Test - SQL Query Preview")
        print("=" * 70)
        print()

        analyzer = QueryAnalyzer()

        # Test queries with preview
        test_queries = [
            "Show active tasks for Ashish in Sprint 2025_5",
            "Show all stories with high risk",
            "Show tasks with overruns",
            "Show hierarchy for Chatbot epic",
            "Show stories with 3 to 5 points assigned to Shruti"
        ]

        print("🔍 Testing Query Preview (Shows generated SQL without execution)")
        print()

        for i, query in enumerate(test_queries, 1):
            print(f"\n{'='*70}")
            print(f"TEST {i}/{len(test_queries)}")
            print(f"{'='*70}\n")

            # Preview the query (shows SQL)
            result = analyzer.preview_query(query)

        print("\n" + "=" * 70)
        print("All tests completed!")
        print("=" * 70)
        print()
        print("💡 TIP: Use analyzer.preview_query(query) to see generated SQL")
        print("💡 TIP: Use analyzer.analyze_and_execute(query, wrappers) to execute")
        print()

    except ValueError as e:
        print(f"QueryAnalyzer not configured: {e}")
        print("Set AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_KEY environment variables to test.")
    except Exception as e:
        print(f"Error during testing: {e}")
        import traceback
        traceback.print_exc()
