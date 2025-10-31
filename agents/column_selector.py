"""
Column Selector - Dynamic column selection based on query context
Determines which columns to show based on user query and importance
"""
from typing import List, Set, Dict


class ColumnSelector:
    """
    Intelligently selects columns to display based on query context.
    Always includes important columns + relevant columns based on filters.
    """

    # Define column importance and categories
    TASK_COLUMNS = {
        # Always show (Level 1 - Core identification)
        "essential": [
            "task_title",
            "state",
            "assigned_to",
            "sprint"
        ],
        # Show when relevant (Level 2 - Context)
        "context": [
            "user_story_title",
            "feature_title",
            "epic_title"
        ],
        # Show when specifically requested (Level 3 - Details)
        "effort": [
            "original_estimate",
            "remaining_work",
            "completed_work",
            "overrun"
        ],
        "metadata": [
            "task_id",
            "priority",
            "activity",
            "tags"
        ],
        "dates": [
            "created_date",
            "activated_date",
            "closed_date"
        ],
        "hierarchy_ids": [
            "epic_id",
            "feature_id",
            "user_story_id"
        ],
        "paths": [
            "iteration_path",
            "area_path"
        ],
        "other": [
            "description"
        ]
    }

    STORY_COLUMNS = {
        "essential": [
            "title",
            "state",
            "assigned_to",
            "sprint",
            "story_points"
        ],
        "context": [
            "priority",
            "risk"
        ],
        "effort": [
            "original_estimate",
            "remaining_work",
            "completed_work"
        ],
        "metadata": [
            "id",
            "tags",
            "value_area"
        ],
        "dates": [
            "created_date",
            "closed_date",
            "activated_date",
            "resolved_date"
        ],
        "paths": [
            "iteration_path",
            "area_path"
        ]
    }

    HIERARCHY_COLUMNS = {
        "essential": [
            "epic_title",
            "feature_title",
            "story_title",
            "story_state",
            "story_assigned_to"
        ],
        "context": [
            "epic_state",
            "feature_state"
        ],
        "metadata": [
            "epic_id",
            "feature_id",
            "story_id",
            "story_url"
        ],
        "paths": [
            "iteration_path",
            "area_path"
        ]
    }

    @staticmethod
    def select_columns(
        table: str,
        filters: Dict,
        user_query: str = ""
    ) -> List[str]:
        """
        Select appropriate columns based on table, filters, and query.

        Args:
            table: Target table (tasks, stories, hierarchy)
            filters: Dictionary of applied filters
            user_query: Original user query (optional, for context)

        Returns:
            List of column names to SELECT
        """
        if table == "tasks":
            columns_def = ColumnSelector.TASK_COLUMNS
        elif table == "stories":
            columns_def = ColumnSelector.STORY_COLUMNS
        elif table == "hierarchy":
            columns_def = ColumnSelector.HIERARCHY_COLUMNS
        else:
            # Default: return all essential columns
            return []

        # Calculate all valid columns first
        all_valid_columns = set()
        for category in columns_def.values():
            all_valid_columns.update(category)

        # Always include essential columns
        selected = set(columns_def["essential"])

        # Add context columns
        selected.update(columns_def.get("context", []))

        # Add columns based on filters (conservative approach)
        if filters:
            # If filtering by epic/feature, DON'T auto-add context (it's already in context)
            # Just ensure we show the hierarchy columns we already have
            pass

            # If filtering by effort/time, show effort columns
            if any(k in filters for k in ["original_estimate", "remaining_work", "completed_work", "has_overrun"]):
                if "effort" in columns_def:
                    selected.update(columns_def["effort"])

            # If filtering by dates, show date columns
            if any(k in filters for k in ["created_date", "closed_date", "activated_date"]):
                if "dates" in columns_def:
                    selected.update(columns_def["dates"])

            # Only add specific metadata columns that are actually being filtered
            metadata_filters = ["tags", "priority", "risk", "activity"]
            for filter_key in filters:
                if filter_key in metadata_filters and filter_key in all_valid_columns:
                    selected.add(filter_key)

        # Add columns mentioned in query
        if user_query:
            query_lower = user_query.lower()

            # Check for effort-related keywords
            if any(word in query_lower for word in ["overrun", "estimate", "effort", "hours", "time", "work"]):
                if "effort" in columns_def:
                    selected.update(columns_def["effort"])

            # Check for hierarchy keywords
            if any(word in query_lower for word in ["epic", "feature", "hierarchy"]):
                if "context" in columns_def:
                    selected.update(columns_def["context"])

            # Check for date keywords
            if any(word in query_lower for word in ["date", "when", "created", "closed", "activated"]):
                if "dates" in columns_def:
                    selected.update(columns_def["dates"])

            # Check for risk/priority keywords - only add specific columns mentioned
            if "risk" in query_lower and "risk" in all_valid_columns:
                selected.add("risk")
            if "priority" in query_lower and "priority" in all_valid_columns:
                selected.add("priority")
            if "tag" in query_lower and "tags" in all_valid_columns:
                selected.add("tags")

        # Remove columns that don't exist in the table definition (already calculated above)
        selected = selected.intersection(all_valid_columns)

        # Return columns in a logical order
        ordered_columns = []

        # Essential first
        for col in columns_def.get("essential", []):
            if col in selected:
                ordered_columns.append(col)

        # Context second
        for col in columns_def.get("context", []):
            if col in selected and col not in ordered_columns:
                ordered_columns.append(col)

        # Effort third
        for col in columns_def.get("effort", []):
            if col in selected and col not in ordered_columns:
                ordered_columns.append(col)

        # Metadata fourth
        for col in columns_def.get("metadata", []):
            if col in selected and col not in ordered_columns:
                ordered_columns.append(col)

        # Dates fifth
        for col in columns_def.get("dates", []):
            if col in selected and col not in ordered_columns:
                ordered_columns.append(col)

        # Everything else
        for col in selected:
            if col not in ordered_columns:
                ordered_columns.append(col)

        return ordered_columns

    @staticmethod
    def format_column_list(columns: List[str], indent: str = "    ") -> str:
        """
        Format column list for SQL SELECT clause.

        Args:
            columns: List of column names
            indent: Indentation string

        Returns:
            Formatted column list string
        """
        if not columns:
            return "*"

        return ",\n".join([f"{indent}{col}" for col in columns])


# Test function
if __name__ == "__main__":
    print("=" * 70)
    print("Column Selector Test")
    print("=" * 70)
    print()

    test_cases = [
        {
            "query": "Show active tasks for Ashish",
            "table": "tasks",
            "filters": {"state": "Active", "assigned_to": "Ashish"}
        },
        {
            "query": "Show tasks with overruns",
            "table": "tasks",
            "filters": {"has_overrun": True}
        },
        {
            "query": "Show stories with high risk",
            "table": "stories",
            "filters": {"risk": "High"}
        },
        {
            "query": "Show hierarchy for Chatbot epic",
            "table": "hierarchy",
            "filters": {"epic_title": "Chatbot"}
        },
        {
            "query": "Show tasks in Finance feature with effort details",
            "table": "tasks",
            "filters": {"feature_title": "Finance"}
        }
    ]

    for i, test in enumerate(test_cases, 1):
        print(f"Test {i}: {test['query']}")
        print("-" * 70)
        print(f"Table: {test['table']}")
        print(f"Filters: {test['filters']}")
        print()

        columns = ColumnSelector.select_columns(
            test['table'],
            test['filters'],
            test['query']
        )

        print(f"Selected Columns ({len(columns)}):")
        for col in columns:
            print(f"  - {col}")
        print()
        print("SQL Preview:")
        print(f"SELECT")
        print(ColumnSelector.format_column_list(columns))
        print(f"FROM {test['table']}")
        print()
        print("=" * 70)
        print()
