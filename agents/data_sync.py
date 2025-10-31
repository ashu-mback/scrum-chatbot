"""
Data Sync Agent
Loads CSV files into DuckDB for fast querying
"""
import duckdb
import pandas as pd
import os
from datetime import datetime


class DataSyncAgent:
    def __init__(self, db_path="data/scrum.duckdb"):
        """Initialize DuckDB connection"""
        self.db_path = db_path
        self.conn = duckdb.connect(db_path)
        self.last_sync = None
        self._create_tables()

    def _create_tables(self):
        """Create DuckDB tables matching CSV structure"""

        # Tasks table (from all_tasks_raw_data_*.csv)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                epic_id TEXT,
                epic_title TEXT,
                feature_id TEXT,
                feature_title TEXT,
                user_story_id TEXT,
                user_story_title TEXT,
                task_id TEXT PRIMARY KEY,
                task_title TEXT,
                state TEXT,
                assigned_to TEXT,
                sprint TEXT,
                iteration_path TEXT,
                area_path TEXT,
                original_estimate FLOAT,
                remaining_work FLOAT,
                completed_work FLOAT,
                priority TEXT,
                activity TEXT,
                created_date TEXT,
                activated_date TEXT,
                closed_date TEXT,
                tags TEXT,
                description TEXT
            )
        """)

        # Stories table (from all_user_stories_raw_data_*.csv)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS stories (
                id TEXT PRIMARY KEY,
                title TEXT,
                state TEXT,
                assigned_to TEXT,
                sprint TEXT,
                iteration_path TEXT,
                story_points FLOAT,
                priority TEXT,
                original_estimate FLOAT,
                remaining_work FLOAT,
                completed_work FLOAT,
                created_date TEXT,
                closed_date TEXT,
                activated_date TEXT,
                resolved_date TEXT,
                area_path TEXT,
                tags TEXT,
                risk TEXT,
                value_area TEXT
            )
        """)

        # Hierarchy table (from work_item_hierarchy_*.csv)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS hierarchy (
                epic_id TEXT,
                epic_title TEXT,
                epic_state TEXT,
                feature_id TEXT,
                feature_title TEXT,
                feature_state TEXT,
                story_id TEXT PRIMARY KEY,
                story_title TEXT,
                story_state TEXT,
                story_assigned_to TEXT,
                area_path TEXT,
                iteration_path TEXT,
                story_url TEXT
            )
        """)

        # Create indexes for performance
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_story ON tasks(user_story_id)")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_assignee ON tasks(assigned_to)")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_hierarchy_story ON hierarchy(story_id)")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_stories_id ON stories(id)")

    def sync_from_csv(self):
        """Load CSVs into DuckDB"""
        try:
            # Load tasks
            if os.path.exists('data/tasks.csv'):
                tasks_df = pd.read_csv('data/tasks.csv')

                # Rename columns to match table schema
                tasks_df.columns = [
                    'epic_id', 'epic_title', 'feature_id', 'feature_title',
                    'user_story_id', 'user_story_title', 'task_id', 'task_title',
                    'state', 'assigned_to', 'sprint', 'iteration_path', 'area_path',
                    'original_estimate', 'remaining_work', 'completed_work',
                    'priority', 'activity', 'created_date', 'activated_date',
                    'closed_date', 'tags', 'description'
                ]

                # Remove duplicates from dataframe based on task_id
                tasks_df = tasks_df.drop_duplicates(subset=['task_id'], keep='last')

                # Drop and recreate table to avoid constraint violations
                self.conn.execute("DROP TABLE IF EXISTS tasks")
                self.conn.execute("""
                    CREATE TABLE tasks (
                        epic_id TEXT,
                        epic_title TEXT,
                        feature_id TEXT,
                        feature_title TEXT,
                        user_story_id TEXT,
                        user_story_title TEXT,
                        task_id TEXT PRIMARY KEY,
                        task_title TEXT,
                        state TEXT,
                        assigned_to TEXT,
                        sprint TEXT,
                        iteration_path TEXT,
                        area_path TEXT,
                        original_estimate FLOAT,
                        remaining_work FLOAT,
                        completed_work FLOAT,
                        priority TEXT,
                        activity TEXT,
                        created_date TEXT,
                        activated_date TEXT,
                        closed_date TEXT,
                        tags TEXT,
                        description TEXT
                    )
                """)
                self.conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_story ON tasks(user_story_id)")
                self.conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_assignee ON tasks(assigned_to)")
                self.conn.execute("INSERT INTO tasks SELECT * FROM tasks_df")
                print(f"✓ Loaded {len(tasks_df)} tasks")
            else:
                print("⚠ data/tasks.csv not found")

            # Load stories
            if os.path.exists('data/stories.csv'):
                stories_df = pd.read_csv('data/stories.csv')

                # Rename columns to match table schema
                stories_df.columns = [
                    'id', 'title', 'state', 'assigned_to', 'sprint', 'iteration_path',
                    'story_points', 'priority', 'original_estimate', 'remaining_work',
                    'completed_work', 'created_date', 'closed_date', 'activated_date',
                    'resolved_date', 'area_path', 'tags', 'risk', 'value_area'
                ]

                # Remove duplicates from dataframe based on id
                stories_df = stories_df.drop_duplicates(subset=['id'], keep='last')

                # Drop and recreate table to avoid constraint violations
                self.conn.execute("DROP TABLE IF EXISTS stories")
                self.conn.execute("""
                    CREATE TABLE stories (
                        id TEXT PRIMARY KEY,
                        title TEXT,
                        state TEXT,
                        assigned_to TEXT,
                        sprint TEXT,
                        iteration_path TEXT,
                        story_points FLOAT,
                        priority TEXT,
                        original_estimate FLOAT,
                        remaining_work FLOAT,
                        completed_work FLOAT,
                        created_date TEXT,
                        closed_date TEXT,
                        activated_date TEXT,
                        resolved_date TEXT,
                        area_path TEXT,
                        tags TEXT,
                        risk TEXT,
                        value_area TEXT
                    )
                """)
                self.conn.execute("CREATE INDEX IF NOT EXISTS idx_stories_id ON stories(id)")
                self.conn.execute("INSERT INTO stories SELECT * FROM stories_df")
                print(f"✓ Loaded {len(stories_df)} stories")
            else:
                print("⚠ data/stories.csv not found")

            # Load hierarchy
            if os.path.exists('data/hierarchy.csv'):
                hierarchy_df = pd.read_csv('data/hierarchy.csv')

                # Rename columns to match table schema
                hierarchy_df.columns = [
                    'epic_id', 'epic_title', 'epic_state', 'feature_id', 'feature_title',
                    'feature_state', 'story_id', 'story_title', 'story_state',
                    'story_assigned_to', 'area_path', 'iteration_path', 'story_url'
                ]

                # Remove duplicates from dataframe based on story_id
                hierarchy_df = hierarchy_df.drop_duplicates(subset=['story_id'], keep='last')

                # Drop and recreate table to avoid constraint violations
                self.conn.execute("DROP TABLE IF EXISTS hierarchy")
                self.conn.execute("""
                    CREATE TABLE hierarchy (
                        epic_id TEXT,
                        epic_title TEXT,
                        epic_state TEXT,
                        feature_id TEXT,
                        feature_title TEXT,
                        feature_state TEXT,
                        story_id TEXT PRIMARY KEY,
                        story_title TEXT,
                        story_state TEXT,
                        story_assigned_to TEXT,
                        area_path TEXT,
                        iteration_path TEXT,
                        story_url TEXT
                    )
                """)
                self.conn.execute("CREATE INDEX IF NOT EXISTS idx_hierarchy_story ON hierarchy(story_id)")
                self.conn.execute("INSERT INTO hierarchy SELECT * FROM hierarchy_df")
                print(f"✓ Loaded {len(hierarchy_df)} hierarchy entries")
            else:
                print("⚠ data/hierarchy.csv not found")

            self.last_sync = datetime.now()
            return True

        except Exception as e:
            print(f"✗ Sync error: {str(e)}")
            return False

    def query(self, sql):
        """Execute SQL query and return DataFrame"""
        try:
            return self.conn.execute(sql).fetchdf()
        except Exception as e:
            print(f"Query error: {str(e)}")
            return pd.DataFrame()

    def get_stats(self):
        """Get database statistics"""
        try:
            tasks_count = self.conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
            stories_count = self.conn.execute("SELECT COUNT(*) FROM stories").fetchone()[0]
            hierarchy_count = self.conn.execute("SELECT COUNT(*) FROM hierarchy").fetchone()[0]

            return {
                "tasks": tasks_count,
                "stories": stories_count,
                "hierarchy": hierarchy_count,
                "last_sync": self.last_sync.strftime('%Y-%m-%d %H:%M:%S') if self.last_sync else "Never"
            }
        except:
            return {
                "tasks": 0,
                "stories": 0,
                "hierarchy": 0,
                "last_sync": "Never"
            }

    def close(self):
        """Close database connection"""
        self.conn.close()


if __name__ == "__main__":
    # Test sync
    sync_agent = DataSyncAgent()
    print("Testing data sync...")
    sync_agent.sync_from_csv()
    stats = sync_agent.get_stats()
    print(f"\nDatabase stats: {stats}")
