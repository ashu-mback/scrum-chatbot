"""
Query Wrappers
Wrapper functions that call stored procedures and execute queries
"""
import pandas as pd
from typing import Dict, Optional, Any

try:
    from agents.stored_procedures import StoredProcedures
except ModuleNotFoundError:
    from stored_procedures import StoredProcedures


class QueryWrappers:
    """
    Wrapper functions for executing parameterized queries.
    Each wrapper calls a stored procedure and executes the query.
    """

    def __init__(self, db_connection):
        """
        Initialize with DuckDB connection.

        Args:
            db_connection: DuckDB connection object (from DataSyncAgent)
        """
        self.conn = db_connection
        self.stored_procs = StoredProcedures()

    def query_hierarchy_wrapper(self, filter_params: Dict[str, Any], user_query: str = "") -> Dict:
        """
        Query hierarchy table with dynamic filters.

        Args:
            filter_params: Dictionary with filter parameters
                - epic_title: str
                - epic_state: str
                - feature_title: str
                - feature_state: str
                - story_title: str
                - story_state: str
                - story_assigned_to: str
                - story_url: str
                - limit: int (default: 50)
            user_query: Original user query for context (optional)

        Returns:
            Dict with message, data, sql, filter_count, row_count
        """
        try:
            # Extract parameters with defaults
            epic_title = filter_params.get('epic_title')
            epic_state = filter_params.get('epic_state')
            feature_title = filter_params.get('feature_title')
            feature_state = filter_params.get('feature_state')
            story_title = filter_params.get('story_title')
            story_state = filter_params.get('story_state')
            story_assigned_to = filter_params.get('story_assigned_to')
            story_url = filter_params.get('story_url')
            limit = filter_params.get('limit', 50)

            # Build SQL query using stored procedure
            sql, params = self.stored_procs.query_hierarchy(
                epic_title=epic_title,
                epic_state=epic_state,
                feature_title=feature_title,
                feature_state=feature_state,
                story_title=story_title,
                story_state=story_state,
                story_assigned_to=story_assigned_to,
                story_url=story_url,
                limit=limit,
                user_query=user_query
            )

            # Execute query
            results = self.conn.execute(sql, params).fetchdf()

            # Count active filters
            filter_count = sum(1 for v in filter_params.values() if v is not None and v != "")

            return {
                "message": f"Found {len(results)} hierarchy items ({filter_count} filters applied)",
                "data": results,
                "sql": sql,
                "params": params,
                "filter_count": filter_count,
                "row_count": len(results),
                "table": "hierarchy"
            }

        except Exception as e:
            return {
                "message": f"❌ Error querying hierarchy: {str(e)}",
                "data": pd.DataFrame(),
                "sql": None,
                "params": None,
                "filter_count": 0,
                "row_count": 0,
                "table": "hierarchy",
                "error": str(e)
            }

    def query_stories_wrapper(self, filter_params: Dict[str, Any], user_query: str = "") -> Dict:
        """
        Query stories table with dynamic filters.

        Args:
            filter_params: Dictionary with filter parameters
                - title: str
                - state: str
                - assigned_to: str
                - sprint: str
                - story_points: float
                - story_points_min: float
                - story_points_max: float
                - priority: str
                - original_estimate: float
                - remaining_work: float
                - completed_work: float
                - tags: str
                - risk: str
                - value_area: str
                - limit: int (default: 50)
            user_query: Original user query for context (optional)

        Returns:
            Dict with message, data, sql, filter_count, row_count
        """
        try:
            # Extract parameters
            title = filter_params.get('title')
            state = filter_params.get('state')
            assigned_to = filter_params.get('assigned_to')
            sprint = filter_params.get('sprint')
            story_points = filter_params.get('story_points')
            story_points_min = filter_params.get('story_points_min')
            story_points_max = filter_params.get('story_points_max')
            priority = filter_params.get('priority')
            original_estimate = filter_params.get('original_estimate')
            remaining_work = filter_params.get('remaining_work')
            completed_work = filter_params.get('completed_work')
            tags = filter_params.get('tags')
            risk = filter_params.get('risk')
            value_area = filter_params.get('value_area')
            limit = filter_params.get('limit', 50)

            # Build SQL query using stored procedure
            sql, params = self.stored_procs.query_stories(
                title=title,
                state=state,
                assigned_to=assigned_to,
                sprint=sprint,
                story_points=story_points,
                story_points_min=story_points_min,
                story_points_max=story_points_max,
                priority=priority,
                original_estimate=original_estimate,
                remaining_work=remaining_work,
                completed_work=completed_work,
                tags=tags,
                risk=risk,
                value_area=value_area,
                limit=limit,
                user_query=user_query
            )

            # Execute query
            results = self.conn.execute(sql, params).fetchdf()

            # Count active filters (excluding limit)
            filter_count = sum(1 for k, v in filter_params.items()
                             if k != 'limit' and v is not None and v != "")

            return {
                "message": f"Found {len(results)} stories ({filter_count} filters applied)",
                "data": results,
                "sql": sql,
                "params": params,
                "filter_count": filter_count,
                "row_count": len(results),
                "table": "stories"
            }

        except Exception as e:
            return {
                "message": f"❌ Error querying stories: {str(e)}",
                "data": pd.DataFrame(),
                "sql": None,
                "params": None,
                "filter_count": 0,
                "row_count": 0,
                "table": "stories",
                "error": str(e)
            }

    def query_tasks_wrapper(self, filter_params: Dict[str, Any], user_query: str = "") -> Dict:
        """
        Query tasks table with dynamic filters.

        Args:
            filter_params: Dictionary with filter parameters
                - epic_title: str
                - feature_title: str
                - user_story_title: str
                - task_title: str
                - state: str
                - assigned_to: str
                - sprint: str
                - original_estimate: float
                - remaining_work: float
                - completed_work: float
                - priority: str
                - activity: str
                - tags: str
                - has_overrun: bool
                - limit: int (default: 50)
            user_query: Original user query for context (optional)

        Returns:
            Dict with message, data, sql, filter_count, row_count
        """
        try:
            # Extract parameters
            epic_title = filter_params.get('epic_title')
            feature_title = filter_params.get('feature_title')
            user_story_title = filter_params.get('user_story_title')
            task_title = filter_params.get('task_title')
            state = filter_params.get('state')
            assigned_to = filter_params.get('assigned_to')
            sprint = filter_params.get('sprint')
            original_estimate = filter_params.get('original_estimate')
            remaining_work = filter_params.get('remaining_work')
            completed_work = filter_params.get('completed_work')
            priority = filter_params.get('priority')
            activity = filter_params.get('activity')
            tags = filter_params.get('tags')
            has_overrun = filter_params.get('has_overrun')
            limit = filter_params.get('limit', 50)

            # Build SQL query using stored procedure
            sql, params = self.stored_procs.query_tasks(
                epic_title=epic_title,
                feature_title=feature_title,
                user_story_title=user_story_title,
                task_title=task_title,
                state=state,
                assigned_to=assigned_to,
                sprint=sprint,
                original_estimate=original_estimate,
                remaining_work=remaining_work,
                completed_work=completed_work,
                priority=priority,
                activity=activity,
                tags=tags,
                has_overrun=has_overrun,
                limit=limit,
                user_query=user_query
            )

            # Execute query
            results = self.conn.execute(sql, params).fetchdf()

            # Count active filters (excluding limit)
            filter_count = sum(1 for k, v in filter_params.items()
                             if k != 'limit' and v is not None and v != "")

            return {
                "message": f"Found {len(results)} tasks ({filter_count} filters applied)",
                "data": results,
                "sql": sql,
                "params": params,
                "filter_count": filter_count,
                "row_count": len(results),
                "table": "tasks"
            }

        except Exception as e:
            return {
                "message": f"❌ Error querying tasks: {str(e)}",
                "data": pd.DataFrame(),
                "sql": None,
                "params": None,
                "filter_count": 0,
                "row_count": 0,
                "table": "tasks",
                "error": str(e)
            }

    def query_generic(self, table: str, filter_params: Dict[str, Any], user_query: str = "") -> Dict:
        """
        Generic query wrapper that routes to appropriate table wrapper.

        Args:
            table: Table name ("hierarchy", "stories", or "tasks")
            filter_params: Dictionary with filter parameters
            user_query: Original user query for context (optional)

        Returns:
            Dict with query results
        """
        if table == "hierarchy":
            return self.query_hierarchy_wrapper(filter_params, user_query)
        elif table == "stories":
            return self.query_stories_wrapper(filter_params, user_query)
        elif table == "tasks":
            return self.query_tasks_wrapper(filter_params, user_query)
        else:
            return {
                "message": f"❌ Unknown table: {table}",
                "data": pd.DataFrame(),
                "sql": None,
                "params": None,
                "filter_count": 0,
                "row_count": 0,
                "table": table,
                "error": f"Unknown table: {table}"
            }


# Test functions
if __name__ == "__main__":
    import duckdb

    print("=" * 60)
    print("QueryWrappers Test")
    print("=" * 60)
    print()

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

    conn.execute("""
        CREATE TABLE stories (
            id TEXT, title TEXT, state TEXT, assigned_to TEXT, sprint TEXT,
            iteration_path TEXT, story_points FLOAT, priority TEXT,
            original_estimate FLOAT, remaining_work FLOAT, completed_work FLOAT,
            created_date TEXT, closed_date TEXT, activated_date TEXT, resolved_date TEXT,
            area_path TEXT, tags TEXT, risk TEXT, value_area TEXT
        )
    """)

    conn.execute("""
        INSERT INTO stories VALUES
        ('S1', 'Implement chatbot NLP', 'Active', 'Anand, Ashish', 'Sprint 2025_5',
         'Sprint 5', 5.0, '1', 40.0, 20.0, 20.0, '2025-01-01', NULL, '2025-01-02', NULL,
         'Product', 'AI; Chatbot', NULL, 'Business')
    """)

    conn.execute("""
        CREATE TABLE tasks (
            epic_id TEXT, epic_title TEXT, feature_id TEXT, feature_title TEXT,
            user_story_id TEXT, user_story_title TEXT, task_id TEXT, task_title TEXT,
            state TEXT, assigned_to TEXT, sprint TEXT, iteration_path TEXT, area_path TEXT,
            original_estimate FLOAT, remaining_work FLOAT, completed_work FLOAT,
            priority TEXT, activity TEXT, created_date TEXT, activated_date TEXT,
            closed_date TEXT, tags TEXT, description TEXT
        )
    """)

    conn.execute("""
        INSERT INTO tasks VALUES
        ('E1', 'Chatbot- Automated', 'F1', 'Feature - Automated',
         'S1', 'Implement chatbot NLP', 'T1', 'Setup NLP pipeline',
         'Active', 'Anand, Ashish', 'Sprint 2025_5', 'Sprint 5', 'Product',
         8.0, 4.0, 6.0, '2', 'Development', '2025-01-01', '2025-01-02',
         NULL, 'Backend', 'Setup initial NLP pipeline')
    """)

    # Initialize wrapper
    wrappers = QueryWrappers(conn)

    # Test 1: Query hierarchy
    print("1. Test Hierarchy Query")
    print("-" * 60)
    result = wrappers.query_hierarchy_wrapper({
        'epic_title': 'Chatbot',
        'story_state': 'Active'
    })
    print(f"Message: {result['message']}")
    print(f"Rows: {result['row_count']}")
    print(f"Filters: {result['filter_count']}")
    print(f"Data:\n{result['data']}")
    print()

    # Test 2: Query stories
    print("2. Test Stories Query")
    print("-" * 60)
    result = wrappers.query_stories_wrapper({
        'assigned_to': 'Ashish',
        'state': 'Active'
    })
    print(f"Message: {result['message']}")
    print(f"Rows: {result['row_count']}")
    print(f"Filters: {result['filter_count']}")
    print(f"Data:\n{result['data']}")
    print()

    # Test 3: Query tasks
    print("3. Test Tasks Query")
    print("-" * 60)
    result = wrappers.query_tasks_wrapper({
        'assigned_to': 'Ashish',
        'has_overrun': False
    })
    print(f"Message: {result['message']}")
    print(f"Rows: {result['row_count']}")
    print(f"Filters: {result['filter_count']}")
    print(f"Data:\n{result['data']}")
    print()

    # Test 4: Generic query
    print("4. Test Generic Query")
    print("-" * 60)
    result = wrappers.query_generic('tasks', {
        'state': 'Active'
    })
    print(f"Message: {result['message']}")
    print(f"Rows: {result['row_count']}")
    print()

    conn.close()
    print("=" * 60)
    print("All tests completed!")
    print("=" * 60)
