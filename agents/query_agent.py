"""
Query Agent
NLU-powered query handler with thinking steps tracking
Supports both legacy NLU-based routing and new dynamic query system
"""
import re
from typing import Optional, Dict

try:
    from agents.thinking_steps import ThinkingStepsManager
    from agents.query_wrappers import QueryWrappers
    from agents.analysis_template import QueryAnalyzer
except ModuleNotFoundError:
    from .thinking_steps import ThinkingStepsManager
    from .query_wrappers import QueryWrappers
    from .analysis_template import QueryAnalyzer


class QueryAgent:
    def __init__(self, data_sync_agent, nlu_engine, use_dynamic_queries=True):
        """
        Initialize with data sync agent and NLU engine.

        Args:
            data_sync_agent: DataSyncAgent instance
            nlu_engine: NLUEngine instance (required)
            use_dynamic_queries: If True, use new dynamic query system (default: True)
        """
        self.db = data_sync_agent
        self.nlu = nlu_engine
        self.use_dynamic_queries = use_dynamic_queries

        if not nlu_engine:
            raise ValueError("NLUEngine is required. Pattern-based matching has been removed.")

        # Initialize new dynamic query system
        if use_dynamic_queries:
            try:
                self.query_wrappers = QueryWrappers(data_sync_agent.conn)
                self.query_analyzer = QueryAnalyzer()
                print("✓ Dynamic query system initialized")
            except Exception as e:
                print(f"⚠ Failed to initialize dynamic query system: {e}")
                self.use_dynamic_queries = False

    def process_query_dynamic(self, user_input: str) -> Dict:
        """
        Process query using new dynamic query system with LLM-based filter extraction.

        Args:
            user_input: User's natural language query

        Returns:
            Dict with message, data, sql, and thinking_steps
        """
        # Initialize thinking steps
        thinking_steps = ThinkingStepsManager.initialize()

        try:
            # === STEP 1: CLASSIFY INTENT ===
            thinking_steps['step1'] = ThinkingStepsManager.update_step1_intent(user_input)

            # === STEP 2: EXTRACT FILTERS USING LLM ===
            extraction_result = self.query_analyzer.extract_filter_params(user_input)
            table = extraction_result['table']
            filters = extraction_result['filters']

            # Format filter summary for thinking steps
            filter_summary = ", ".join([f"{k}={v}" for k, v in filters.items() if v is not None])
            thinking_steps['step2'] = f"**Step 2: Extract Filters**\n✅ Detected table: `{table}`\n✅ Filters: {filter_summary or 'None'}"

            # === STEP 3: ROUTE TO APPROPRIATE TABLE ===
            thinking_steps['step3'] = ThinkingStepsManager.update_step3_routing(f'query_{table}_wrapper', filter_summary)

            # === STEP 4: BUILD & EXECUTE SQL ===
            result = self.query_wrappers.query_generic(table, filters)

            if result.get('error'):
                thinking_steps['step4'] = ThinkingStepsManager.update_step4_error()
                thinking_steps['step5'] = ThinkingStepsManager.update_step5_error()
            else:
                # Format filters for thinking steps
                if filters:
                    filter_desc = ", ".join([f"{k} = '{v}'" for k, v in filters.items() if v is not None])
                    thinking_steps['step4'] = ThinkingStepsManager.update_step4_filters(filter_desc)
                else:
                    thinking_steps['step4'] = ThinkingStepsManager.update_step4_no_filters()

                # === STEP 5: RETURN RESULTS ===
                thinking_steps['step5'] = ThinkingStepsManager.update_step5_success(
                    result['row_count'],
                    f"Found {result['row_count']} {table} ({result['filter_count']} filters)"
                )

            # Add thinking steps to result
            result['thinking_steps'] = thinking_steps
            return result

        except Exception as e:
            thinking_steps['step3'] = ThinkingStepsManager.update_step3_error(str(e))
            thinking_steps['step4'] = ThinkingStepsManager.update_step4_error()
            thinking_steps['step5'] = ThinkingStepsManager.update_step5_error()

            return {
                "message": f"❌ Error processing query: {str(e)}",
                "data": None,
                "sql": None,
                "thinking_steps": thinking_steps
            }

    def process_query(self, user_input: str) -> Dict:
        """
        Process user query using NLU and return results with thinking steps.
        Routes to dynamic query system if enabled, otherwise uses legacy routing.

        Args:
            user_input: User's natural language query

        Returns:
            Dict with message, data, sql, and thinking_steps
        """
        # Use new dynamic query system if enabled
        if self.use_dynamic_queries:
            try:
                return self.process_query_dynamic(user_input)
            except Exception as e:
                print(f"⚠ Dynamic query failed, falling back to legacy: {e}")
                # Fall through to legacy system

        # Initialize thinking steps - exactly 5 steps
        thinking_steps = ThinkingStepsManager.initialize()

        try:
            # === STEP 1: CLASSIFY INTENT ===
            # (Not used in query flow, but kept for consistency)
            thinking_steps['step1'] = ThinkingStepsManager.update_step1_intent(user_input)

            # === STEP 2: EXTRACT PARAMETERS ===
            params = self.nlu.extract_query_params(user_input)
            thinking_steps['step2'] = ThinkingStepsManager.update_step2_params(params)

            # === STEP 3: ROUTE QUERY ===
            assignee = params.get('assignee')
            work_item_type = params.get('work_item_type')
            status = params.get('status')
            time_filter = params.get('time_filter')

            result = None

            # Route based on extracted parameters
            if time_filter == 'overrun':
                thinking_steps['step3'] = ThinkingStepsManager.update_step3_routing('_query_tasks_with_overruns')
                result = self._query_tasks_with_overruns(thinking_steps)

            elif time_filter == 'velocity':
                thinking_steps['step3'] = ThinkingStepsManager.update_step3_routing('_query_sprint_velocity')
                result = self._query_sprint_velocity(thinking_steps)

            elif work_item_type == 'task' and assignee:
                thinking_steps['step3'] = ThinkingStepsManager.update_step3_routing('_query_tasks_by_assignee', assignee)
                result = self._query_tasks_by_assignee(assignee.capitalize(), thinking_steps)

            elif work_item_type == 'story' and assignee:
                thinking_steps['step3'] = ThinkingStepsManager.update_step3_routing('_query_stories_by_assignee', assignee)
                result = self._query_stories_by_assignee(assignee.capitalize(), thinking_steps)

            elif work_item_type == 'story' and 'risk' in user_input.lower():
                thinking_steps['step3'] = ThinkingStepsManager.update_step3_routing('_query_high_risk_stories')
                result = self._query_high_risk_stories(thinking_steps)

            elif work_item_type == 'task' and status:
                thinking_steps['step3'] = ThinkingStepsManager.update_step3_routing('_query_tasks_by_state', status)
                result = self._query_tasks_by_state(status, thinking_steps)

            elif work_item_type == 'story' and status:
                thinking_steps['step3'] = ThinkingStepsManager.update_step3_routing('_query_stories_by_state', status)
                result = self._query_stories_by_state(status, thinking_steps)

            elif work_item_type == 'hierarchy' or 'hierarchy' in user_input.lower():
                thinking_steps['step3'] = ThinkingStepsManager.update_step3_routing('_query_hierarchy')
                result = self._query_hierarchy(thinking_steps)

            elif work_item_type == 'task':
                thinking_steps['step3'] = ThinkingStepsManager.update_step3_routing('_query_all_tasks')
                result = self._query_all_tasks(thinking_steps)

            elif work_item_type == 'story':
                thinking_steps['step3'] = ThinkingStepsManager.update_step3_routing('_query_all_stories')
                result = self._query_all_stories(thinking_steps)

            else:
                # Default: show help
                thinking_steps['step3'] = ThinkingStepsManager.update_step3_no_match()
                thinking_steps['step4'] = ThinkingStepsManager.update_step4_failed()
                thinking_steps['step5'] = ThinkingStepsManager.update_step5_help()
                result = self._show_help(thinking_steps)

            # Add thinking steps to result
            result['thinking_steps'] = thinking_steps
            return result

        except Exception as e:
            thinking_steps['step3'] = ThinkingStepsManager.update_step3_error(str(e))
            thinking_steps['step4'] = ThinkingStepsManager.update_step4_error()
            thinking_steps['step5'] = ThinkingStepsManager.update_step5_error()

            return {
                "message": f"❌ Error processing query: {str(e)}",
                "data": None,
                "sql": None,
                "thinking_steps": thinking_steps
            }

    # Query methods (updated with thinking steps)

    def _query_tasks_with_overruns(self, thinking_steps: Dict):
        """Get tasks with time overruns"""
        sql = """
        SELECT
            task_title,
            assigned_to,
            original_estimate,
            completed_work,
            (completed_work - original_estimate) as overrun,
            state,
            user_story_title
        FROM tasks
        WHERE completed_work > original_estimate
        ORDER BY overrun DESC
        LIMIT 20
        """

        thinking_steps['step4'] = ThinkingStepsManager.update_step4_filters("completed_work > original_estimate")

        results = self.db.query(sql)

        thinking_steps['step5'] = ThinkingStepsManager.update_step5_success(len(results), f"Found {len(results)} tasks with overruns")

        return {
            "message": f"Found {len(results)} tasks with time overruns",
            "data": results,
            "sql": sql
        }

    def _query_tasks_by_assignee(self, assignee, thinking_steps: Dict):
        """Get tasks by assignee"""
        sql = f"""
        SELECT
            task_title,
            state,
            sprint,
            original_estimate,
            completed_work,
            remaining_work,
            user_story_title
        FROM tasks
        WHERE assigned_to LIKE '%{assignee}%'
        ORDER BY state, sprint DESC
        LIMIT 20
        """

        thinking_steps['step4'] = ThinkingStepsManager.update_step4_filters(f"Assigned To = '{assignee}'")

        results = self.db.query(sql)

        thinking_steps['step5'] = ThinkingStepsManager.update_step5_success(len(results), f"Found {len(results)} tasks for {assignee}")

        return {
            "message": f"Found {len(results)} tasks for {assignee}",
            "data": results,
            "sql": sql
        }

    def _query_stories_by_assignee(self, assignee, thinking_steps: Dict):
        """Get stories by assignee"""
        sql = f"""
        SELECT
            h.epic_title,
            h.feature_title,
            h.story_title,
            s.story_points,
            s.state,
            s.sprint
        FROM hierarchy h
        JOIN stories s ON h.story_id = s.id
        WHERE h.story_assigned_to LIKE '%{assignee}%'
        ORDER BY s.sprint DESC, s.story_points DESC
        LIMIT 20
        """

        thinking_steps['step4'] = ThinkingStepsManager.update_step4_filters(f"Assigned To = '{assignee}'")

        results = self.db.query(sql)

        thinking_steps['step5'] = ThinkingStepsManager.update_step5_success(len(results), f"Found {len(results)} stories for {assignee}")

        return {
            "message": f"Found {len(results)} stories for {assignee}",
            "data": results,
            "sql": sql
        }

    def _query_high_risk_stories(self, thinking_steps: Dict):
        """Get high risk stories"""
        sql = """
        SELECT
            title,
            risk,
            story_points,
            state,
            assigned_to,
            sprint
        FROM stories
        WHERE risk LIKE '%High%'
        ORDER BY story_points DESC
        LIMIT 20
        """

        thinking_steps['step4'] = ThinkingStepsManager.update_step4_filters("Risk = 'High'")

        results = self.db.query(sql)

        thinking_steps['step5'] = ThinkingStepsManager.update_step5_success(len(results), f"Found {len(results)} high-risk stories")

        return {
            "message": f"Found {len(results)} high-risk stories",
            "data": results,
            "sql": sql
        }

    def _query_sprint_velocity(self, thinking_steps: Dict):
        """Get sprint velocity"""
        sql = """
        SELECT
            sprint,
            COUNT(*) as story_count,
            SUM(story_points) as total_points,
            AVG(story_points) as avg_points
        FROM stories
        WHERE state = 'Closed'
        GROUP BY sprint
        ORDER BY sprint DESC
        LIMIT 10
        """

        thinking_steps['step4'] = ThinkingStepsManager.update_step4_filters("State = 'Closed', Grouped by Sprint")

        results = self.db.query(sql)

        thinking_steps['step5'] = ThinkingStepsManager.update_step5_success(len(results), f"Velocity data for {len(results)} sprints")

        return {
            "message": f"Sprint velocity for last {len(results)} sprints",
            "data": results,
            "sql": sql
        }

    def _query_all_tasks(self, thinking_steps: Dict):
        """Get all tasks"""
        sql = """
        SELECT
            task_title,
            state,
            assigned_to,
            sprint,
            original_estimate,
            completed_work,
            user_story_title
        FROM tasks
        ORDER BY sprint DESC, state
        LIMIT 50
        """

        thinking_steps['step4'] = ThinkingStepsManager.update_step4_no_filters()

        results = self.db.query(sql)

        thinking_steps['step5'] = ThinkingStepsManager.update_step5_success(len(results), f"Showing {len(results)} recent tasks")

        return {
            "message": f"Showing {len(results)} recent tasks",
            "data": results,
            "sql": sql
        }

    def _query_all_stories(self, thinking_steps: Dict):
        """Get all stories"""
        sql = """
        SELECT
            title,
            story_points,
            state,
            assigned_to,
            sprint,
            risk
        FROM stories
        ORDER BY sprint DESC, story_points DESC
        LIMIT 50
        """

        thinking_steps['step4'] = ThinkingStepsManager.update_step4_no_filters()

        results = self.db.query(sql)

        thinking_steps['step5'] = ThinkingStepsManager.update_step5_success(len(results), f"Showing {len(results)} recent stories")

        return {
            "message": f"Showing {len(results)} recent stories",
            "data": results,
            "sql": sql
        }

    def _query_tasks_by_state(self, state, thinking_steps: Dict):
        """Get tasks by state"""
        sql = f"""
        SELECT
            task_title,
            assigned_to,
            sprint,
            original_estimate,
            remaining_work,
            user_story_title
        FROM tasks
        WHERE state = '{state}'
        ORDER BY sprint DESC
        LIMIT 30
        """

        thinking_steps['step4'] = ThinkingStepsManager.update_step4_filters(f"State = '{state}'")

        results = self.db.query(sql)

        thinking_steps['step5'] = ThinkingStepsManager.update_step5_success(len(results), f"Found {len(results)} tasks in '{state}' state")

        return {
            "message": f"Found {len(results)} tasks in '{state}' state",
            "data": results,
            "sql": sql
        }

    def _query_stories_by_state(self, state, thinking_steps: Dict):
        """Get stories by state"""
        sql = f"""
        SELECT
            title,
            story_points,
            assigned_to,
            sprint,
            risk
        FROM stories
        WHERE state = '{state}'
        ORDER BY sprint DESC, story_points DESC
        LIMIT 30
        """

        thinking_steps['step4'] = ThinkingStepsManager.update_step4_filters(f"State = '{state}'")

        results = self.db.query(sql)

        thinking_steps['step5'] = ThinkingStepsManager.update_step5_success(len(results), f"Found {len(results)} stories in '{state}' state")

        return {
            "message": f"Found {len(results)} stories in '{state}' state",
            "data": results,
            "sql": sql
        }

    def _query_hierarchy(self, thinking_steps: Dict):
        """Get hierarchy view"""
        sql = """
        SELECT
            epic_title,
            feature_title,
            story_title,
            story_state,
            story_assigned_to,
            iteration_path
        FROM hierarchy
        ORDER BY epic_title, feature_title, story_title
        LIMIT 50
        """

        thinking_steps['step4'] = ThinkingStepsManager.update_step4_no_filters()

        results = self.db.query(sql)

        thinking_steps['step5'] = ThinkingStepsManager.update_step5_success(len(results), f"Showing {len(results)} hierarchy items")

        return {
            "message": f"Showing {len(results)} items from hierarchy",
            "data": results,
            "sql": sql
        }

    def _show_help(self, thinking_steps: Dict):
        """Show available query patterns"""
        help_text = """
I can help you with these queries:

**Tasks:**
- "Show tasks with overruns"
- "Show tasks for Ashish"
- "Show all tasks"
- "Show tasks in progress"

**Stories:**
- "Show stories for Ashish"
- "Show all stories"
- "Show high risk stories"
- "Show new stories"

**Analytics:**
- "Show sprint velocity"
- "Show hierarchy"

Try one of these or ask in your own words!
        """
        return {
            "message": help_text,
            "data": None,
            "sql": None
        }


if __name__ == "__main__":
    """Test the QueryAgent with mock data"""
    import pandas as pd
    import duckdb

    print("=" * 60)
    print("QueryAgent Test - With Sample Data")
    print("=" * 60)
    print()

    # Create mock data sync agent
    class MockDataSyncAgent:
        def __init__(self):
            self.conn = duckdb.connect(":memory:")
            self._create_sample_data()

        def _create_sample_data(self):
            """Create sample tables with test data"""
            # Create tasks table
            self.conn.execute("""
                CREATE TABLE tasks (
                    task_title VARCHAR,
                    assigned_to VARCHAR,
                    original_estimate FLOAT,
                    completed_work FLOAT,
                    remaining_work FLOAT,
                    state VARCHAR,
                    sprint VARCHAR,
                    user_story_title VARCHAR
                )
            """)

            # Insert sample task data
            self.conn.execute("""
                INSERT INTO tasks VALUES
                ('Task 1', 'Ashish Kumar', 8.0, 10.0, 0.0, 'Closed', '2025_5', 'Story A'),
                ('Task 2', 'John Doe', 5.0, 5.0, 2.0, 'Active', '2025_5', 'Story B'),
                ('Task 3', 'Ashish Kumar', 6.0, 8.0, 0.0, 'Closed', '2025_4', 'Story C')
            """)

            # Create stories table
            self.conn.execute("""
                CREATE TABLE stories (
                    title VARCHAR,
                    story_points FLOAT,
                    state VARCHAR,
                    assigned_to VARCHAR,
                    sprint VARCHAR,
                    risk VARCHAR
                )
            """)

            # Insert sample story data
            self.conn.execute("""
                INSERT INTO stories VALUES
                ('Story A', 5.0, 'Closed', 'Ashish Kumar', '2025_5', 'Low'),
                ('Story B', 8.0, 'Active', 'John Doe', '2025_5', 'High'),
                ('Story C', 3.0, 'Closed', 'Ashish Kumar', '2025_4', 'Medium')
            """)

            # Create hierarchy table
            self.conn.execute("""
                CREATE TABLE hierarchy (
                    epic_title VARCHAR,
                    feature_title VARCHAR,
                    story_title VARCHAR,
                    story_state VARCHAR,
                    story_assigned_to VARCHAR,
                    story_id INT,
                    iteration_path VARCHAR
                )
            """)

            # Insert sample hierarchy data
            self.conn.execute("""
                INSERT INTO hierarchy VALUES
                ('Epic 1', 'Feature X', 'Story A', 'Closed', 'Ashish Kumar', 1, 'Product Team\\Sprint 2025_5'),
                ('Epic 1', 'Feature X', 'Story B', 'Active', 'John Doe', 2, 'Product Team\\Sprint 2025_5'),
                ('Epic 2', 'Feature Y', 'Story C', 'Closed', 'Ashish Kumar', 3, 'Product Team\\Sprint 2025_4')
            """)

        def query(self, sql: str) -> pd.DataFrame:
            """Execute SQL query and return results"""
            return self.conn.execute(sql).df()

    # Create mock NLU engine
    class MockNLUEngine:
        def extract_query_params(self, user_input: str) -> Dict:
            """Extract parameters from user input using simple pattern matching"""
            params = {}

            input_lower = user_input.lower()

            # Extract assignee
            if 'ashish' in input_lower:
                params['assignee'] = 'Ashish'
            elif 'john' in input_lower:
                params['assignee'] = 'John'

            # Extract work item type
            if 'task' in input_lower:
                params['work_item_type'] = 'task'
            elif 'stor' in input_lower:  # story/stories
                params['work_item_type'] = 'story'
            elif 'hierarchy' in input_lower:
                params['work_item_type'] = 'hierarchy'

            # Extract status
            if 'active' in input_lower or 'progress' in input_lower:
                params['status'] = 'Active'
            elif 'closed' in input_lower or 'complete' in input_lower:
                params['status'] = 'Closed'

            # Extract time filters
            if 'overrun' in input_lower:
                params['time_filter'] = 'overrun'
            elif 'velocity' in input_lower:
                params['time_filter'] = 'velocity'

            return params

    # Initialize agents
    data_sync = MockDataSyncAgent()
    nlu_engine = MockNLUEngine()
    query_agent = QueryAgent(data_sync, nlu_engine)

    # Test queries
    test_queries = [
        "Show tasks with overruns",
        "Show tasks for Ashish",
        "Show all stories",
        "Show high risk stories",
        "Show sprint velocity"
    ]

    for query in test_queries:
        print(f"\n{'='*60}")
        print(f"Query: {query}")
        print(f"{'='*60}")

        result = query_agent.process_query(query)

        print(f"\n📝 Message: {result['message'][:100]}...")

        if result['sql']:
            print(f"\n🔍 SQL:\n{result['sql'][:150]}...")

        if result['data'] is not None and not result['data'].empty:
            print(f"\n📊 Results ({len(result['data'])} rows):")
            print(result['data'].head())

        if result.get('thinking_steps'):
            print(f"\n🧠 Thinking Steps:")
            for step_key, step_val in result['thinking_steps'].items():
                print(f"  {step_val[:80]}...")

    print(f"\n{'='*60}")
    print("Test completed successfully!")
    print(f"{'='*60}")
