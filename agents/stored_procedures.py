"""
Stored Procedures (Query Builders) for DuckDB
Generates dynamic SQL queries based on filter parameters
"""
from typing import Dict, List, Optional, Any

try:
    from agents.column_selector import ColumnSelector
except ModuleNotFoundError:
    try:
        from .column_selector import ColumnSelector
    except ImportError:
        from column_selector import ColumnSelector


class StoredProcedures:
    """
    Query builder class that acts as stored procedures for DuckDB.
    Dynamically builds WHERE clauses based on provided filter parameters.
    """

    @staticmethod
    def _build_where_clause(filters: Dict[str, Any], column_mappings: Dict[str, str]) -> tuple[str, List[Any]]:
        """
        Build WHERE clause from filters.

        Args:
            filters: Dictionary of filter_name -> value
            column_mappings: Dictionary of filter_name -> column_name

        Returns:
            Tuple of (where_clause_string, parameter_values_list)
        """
        conditions = []
        params = []

        for filter_name, value in filters.items():
            if value is None or value == "":
                continue

            column_name = column_mappings.get(filter_name)
            if not column_name:
                continue

            # Handle different value types
            if isinstance(value, str):
                # Text matching with LIKE
                conditions.append(f"{column_name} LIKE ?")
                params.append(f"%{value}%")
            elif isinstance(value, (int, float)):
                # Exact numeric match
                conditions.append(f"{column_name} = ?")
                params.append(value)
            elif isinstance(value, list):
                # IN clause for multiple values
                placeholders = ", ".join(["?" for _ in value])
                conditions.append(f"{column_name} IN ({placeholders})")
                params.extend(value)

        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)
        else:
            where_clause = ""

        return where_clause, params

    @staticmethod
    def query_hierarchy(
        epic_title: Optional[str] = None,
        epic_state: Optional[str] = None,
        feature_title: Optional[str] = None,
        feature_state: Optional[str] = None,
        story_title: Optional[str] = None,
        story_state: Optional[str] = None,
        story_assigned_to: Optional[str] = None,
        story_url: Optional[str] = None,
        limit: int = 50,
        columns: Optional[List[str]] = None,
        user_query: str = ""
    ) -> tuple[str, List[Any]]:
        """
        Build query for hierarchy table.

        Filterable columns (8):
        - epic_title, epic_state, feature_title, feature_state
        - story_title, story_state, story_assigned_to, story_url

        Returns:
            Tuple of (sql_query, parameters)
        """
        # Column mappings
        column_mappings = {
            'epic_title': 'epic_title',
            'epic_state': 'epic_state',
            'feature_title': 'feature_title',
            'feature_state': 'feature_state',
            'story_title': 'story_title',
            'story_state': 'story_state',
            'story_assigned_to': 'story_assigned_to',
            'story_url': 'story_url'
        }

        # Build filters dict from parameters
        filters = {
            'epic_title': epic_title,
            'epic_state': epic_state,
            'feature_title': feature_title,
            'feature_state': feature_state,
            'story_title': story_title,
            'story_state': story_state,
            'story_assigned_to': story_assigned_to,
            'story_url': story_url
        }

        # Build WHERE clause
        where_clause, params = StoredProcedures._build_where_clause(filters, column_mappings)

        # Select columns dynamically
        if columns is None:
            columns = ColumnSelector.select_columns("hierarchy", filters, user_query)

        if not columns:
            columns = ["epic_title", "feature_title", "story_title", "story_state", "story_assigned_to"]

        column_list = ",\n            ".join(columns)

        # Build full SQL query
        sql = f"""
        SELECT
            {column_list}
        FROM hierarchy
        {where_clause}
        ORDER BY epic_title, feature_title, story_title
        LIMIT {limit}
        """

        return sql, params

    @staticmethod
    def query_stories(
        title: Optional[str] = None,
        state: Optional[str] = None,
        assigned_to: Optional[str] = None,
        sprint: Optional[str] = None,
        story_points: Optional[float] = None,
        story_points_min: Optional[float] = None,
        story_points_max: Optional[float] = None,
        priority: Optional[str] = None,
        original_estimate: Optional[float] = None,
        remaining_work: Optional[float] = None,
        completed_work: Optional[float] = None,
        tags: Optional[str] = None,
        risk: Optional[str] = None,
        value_area: Optional[str] = None,
        limit: int = 50,
        columns: Optional[List[str]] = None,
        user_query: str = ""
    ) -> tuple[str, List[Any]]:
        """
        Build query for stories table.

        Filterable columns (12):
        - title, state, assigned_to, sprint, story_points
        - priority, original_estimate, remaining_work, completed_work
        - tags, risk, value_area

        Special filters:
        - story_points_min, story_points_max for range queries

        Returns:
            Tuple of (sql_query, parameters)
        """
        # Column mappings
        column_mappings = {
            'title': 'title',
            'state': 'state',
            'assigned_to': 'assigned_to',
            'sprint': 'sprint',
            'story_points': 'story_points',
            'priority': 'priority',
            'original_estimate': 'original_estimate',
            'remaining_work': 'remaining_work',
            'completed_work': 'completed_work',
            'tags': 'tags',
            'risk': 'risk',
            'value_area': 'value_area'
        }

        # Build filters dict
        filters = {
            'title': title,
            'state': state,
            'assigned_to': assigned_to,
            'sprint': sprint,
            'story_points': story_points,
            'priority': priority,
            'original_estimate': original_estimate,
            'remaining_work': remaining_work,
            'completed_work': completed_work,
            'tags': tags,
            'risk': risk,
            'value_area': value_area
        }

        # Build WHERE clause
        where_clause, params = StoredProcedures._build_where_clause(filters, column_mappings)

        # Handle story_points range
        if story_points_min is not None or story_points_max is not None:
            range_conditions = []
            if story_points_min is not None:
                range_conditions.append("story_points >= ?")
                params.append(story_points_min)
            if story_points_max is not None:
                range_conditions.append("story_points <= ?")
                params.append(story_points_max)

            if where_clause:
                where_clause += " AND " + " AND ".join(range_conditions)
            else:
                where_clause = "WHERE " + " AND ".join(range_conditions)

        # Select columns dynamically
        if columns is None:
            columns = ColumnSelector.select_columns("stories", filters, user_query)

        if not columns:
            columns = ["title", "state", "assigned_to", "sprint", "story_points"]

        column_list = ",\n            ".join(columns)

        # Build full SQL query
        sql = f"""
        SELECT
            {column_list}
        FROM stories
        {where_clause}
        ORDER BY sprint DESC, story_points DESC
        LIMIT {limit}
        """

        return sql, params

    @staticmethod
    def query_tasks(
        epic_title: Optional[str] = None,
        feature_title: Optional[str] = None,
        user_story_title: Optional[str] = None,
        task_title: Optional[str] = None,
        state: Optional[str] = None,
        assigned_to: Optional[str] = None,
        sprint: Optional[str] = None,
        original_estimate: Optional[float] = None,
        remaining_work: Optional[float] = None,
        completed_work: Optional[float] = None,
        priority: Optional[str] = None,
        activity: Optional[str] = None,
        tags: Optional[str] = None,
        has_overrun: Optional[bool] = None,
        limit: int = 50,
        columns: Optional[List[str]] = None,
        user_query: str = ""
    ) -> tuple[str, List[Any]]:
        """
        Build query for tasks table.

        Filterable columns (13):
        - epic_title, feature_title, user_story_title, task_title
        - state, assigned_to, sprint
        - original_estimate, remaining_work, completed_work
        - priority, activity, tags

        Special filters:
        - has_overrun: If True, adds WHERE completed_work > original_estimate

        Returns:
            Tuple of (sql_query, parameters)
        """
        # Column mappings
        column_mappings = {
            'epic_title': 'epic_title',
            'feature_title': 'feature_title',
            'user_story_title': 'user_story_title',
            'task_title': 'task_title',
            'state': 'state',
            'assigned_to': 'assigned_to',
            'sprint': 'sprint',
            'original_estimate': 'original_estimate',
            'remaining_work': 'remaining_work',
            'completed_work': 'completed_work',
            'priority': 'priority',
            'activity': 'activity',
            'tags': 'tags'
        }

        # Build filters dict
        filters = {
            'epic_title': epic_title,
            'feature_title': feature_title,
            'user_story_title': user_story_title,
            'task_title': task_title,
            'state': state,
            'assigned_to': assigned_to,
            'sprint': sprint,
            'original_estimate': original_estimate,
            'remaining_work': remaining_work,
            'completed_work': completed_work,
            'priority': priority,
            'activity': activity,
            'tags': tags
        }

        # Build WHERE clause
        where_clause, params = StoredProcedures._build_where_clause(filters, column_mappings)

        # Handle overrun filter
        if has_overrun:
            overrun_condition = "completed_work > original_estimate"
            if where_clause:
                where_clause += f" AND {overrun_condition}"
            else:
                where_clause = f"WHERE {overrun_condition}"

        # Select columns dynamically
        if columns is None:
            columns = ColumnSelector.select_columns("tasks", filters, user_query)

        if not columns:
            columns = ["task_title", "state", "assigned_to", "sprint"]

        # Always add overrun calculation if has_overrun filter or if overrun is in selected columns
        column_list_items = []
        for col in columns:
            if col == "overrun":
                column_list_items.append("(completed_work - original_estimate) as overrun")
            else:
                column_list_items.append(col)

        column_list = ",\n            ".join(column_list_items)

        # Build full SQL query
        sql = f"""
        SELECT
            {column_list}
        FROM tasks
        {where_clause}
        ORDER BY sprint DESC, state
        LIMIT {limit}
        """

        return sql, params


# Test functions
if __name__ == "__main__":
    print("=" * 60)
    print("StoredProcedures Test")
    print("=" * 60)
    print()

    # Test hierarchy query
    print("1. Test Hierarchy Query")
    print("-" * 60)
    sql, params = StoredProcedures.query_hierarchy(
        epic_title="Chatbot",
        story_state="Active"
    )
    print(f"SQL:\n{sql}")
    print(f"Params: {params}")
    print()

    # Test stories query
    print("2. Test Stories Query")
    print("-" * 60)
    sql, params = StoredProcedures.query_stories(
        assigned_to="Ashish",
        state="Active",
        story_points_min=3.0,
        story_points_max=8.0
    )
    print(f"SQL:\n{sql}")
    print(f"Params: {params}")
    print()

    # Test tasks query
    print("3. Test Tasks Query")
    print("-" * 60)
    sql, params = StoredProcedures.query_tasks(
        assigned_to="Ashish",
        has_overrun=True
    )
    print(f"SQL:\n{sql}")
    print(f"Params: {params}")
    print()

    # Test with no filters
    print("4. Test Tasks Query (No Filters)")
    print("-" * 60)
    sql, params = StoredProcedures.query_tasks()
    print(f"SQL:\n{sql}")
    print(f"Params: {params}")
    print()

    print("=" * 60)
    print("All tests completed!")
    print("=" * 60)
