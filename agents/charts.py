"""
Charts Module
Generates analytics charts using Plotly for velocity, burndown, and overruns
"""

import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
from datetime import datetime
from typing import Optional


class ChartGenerator:
    """Generates analytics charts for Scrum data"""

    def __init__(self, data_sync_agent):
        """
        Initialize chart generator with data sync agent.

        Args:
            data_sync_agent: DataSyncAgent instance for querying data
        """
        self.db = data_sync_agent

    def create_velocity_chart(self) -> Optional[go.Figure]:
        """
        Create sprint velocity chart showing story points completed per sprint.

        Returns:
            Plotly figure or None if no data
        """
        try:
            sql = """
            SELECT
                sprint,
                COUNT(*) as story_count,
                SUM(story_points) as total_points,
                AVG(story_points) as avg_points
            FROM stories
            WHERE state = 'Closed' AND sprint IS NOT NULL AND sprint != ''
            GROUP BY sprint
            ORDER BY sprint DESC
            LIMIT 10
            """
            df = self.db.query(sql)

            if df.empty:
                return None

            # Reverse to show chronological order
            df = df.iloc[::-1]

            # Create figure with secondary y-axis
            fig = make_subplots(specs=[[{"secondary_y": True}]])

            # Add story points bar chart
            fig.add_trace(
                go.Bar(
                    x=df['sprint'],
                    y=df['total_points'],
                    name="Story Points",
                    marker_color='#1f77b4',
                    text=df['total_points'],
                    textposition='auto',
                ),
                secondary_y=False,
            )

            # Add story count line chart
            fig.add_trace(
                go.Scatter(
                    x=df['sprint'],
                    y=df['story_count'],
                    name="Story Count",
                    mode='lines+markers',
                    marker_color='#ff7f0e',
                    line=dict(width=3),
                ),
                secondary_y=True,
            )

            # Update layout
            fig.update_layout(
                title="Sprint Velocity (Last 10 Sprints)",
                xaxis_title="Sprint",
                template="plotly_white",
                hovermode='x unified',
                height=400,
                showlegend=True,
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1
                )
            )

            fig.update_yaxes(title_text="Story Points", secondary_y=False)
            fig.update_yaxes(title_text="Story Count", secondary_y=True)

            return fig

        except Exception as e:
            print(f"Error creating velocity chart: {str(e)}")
            return None

    def create_overrun_chart(self) -> Optional[go.Figure]:
        """
        Create chart showing tasks with time overruns.

        Returns:
            Plotly figure or None if no data
        """
        try:
            sql = """
            SELECT
                task_title,
                assigned_to,
                original_estimate,
                completed_work,
                (completed_work - original_estimate) as overrun,
                user_story_title
            FROM tasks
            WHERE completed_work > original_estimate
                AND original_estimate > 0
            ORDER BY overrun DESC
            LIMIT 15
            """
            df = self.db.query(sql)

            if df.empty:
                return None

            # Truncate long task titles
            df['task_short'] = df['task_title'].str[:40] + '...'

            fig = go.Figure()

            # Add original estimate
            fig.add_trace(go.Bar(
                y=df['task_short'],
                x=df['original_estimate'],
                name='Original Estimate',
                orientation='h',
                marker_color='#2ca02c',
                text=df['original_estimate'].round(1),
                textposition='inside',
            ))

            # Add overrun
            fig.add_trace(go.Bar(
                y=df['task_short'],
                x=df['overrun'],
                name='Overrun',
                orientation='h',
                marker_color='#d62728',
                text=df['overrun'].round(1),
                textposition='inside',
            ))

            fig.update_layout(
                title="Top 15 Tasks with Time Overruns",
                xaxis_title="Hours",
                yaxis_title="Task",
                barmode='stack',
                template="plotly_white",
                height=500,
                showlegend=True,
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1
                )
            )

            return fig

        except Exception as e:
            print(f"Error creating overrun chart: {str(e)}")
            return None

    def create_burndown_chart(self, sprint: Optional[str] = None) -> Optional[go.Figure]:
        """
        Create burndown chart for a sprint showing remaining work over time.

        Args:
            sprint: Sprint name (uses latest sprint if None)

        Returns:
            Plotly figure or None if no data
        """
        try:
            # Get latest sprint if not provided
            if not sprint:
                sprint_sql = """
                SELECT sprint
                FROM stories
                WHERE sprint IS NOT NULL AND sprint != ''
                GROUP BY sprint
                ORDER BY sprint DESC
                LIMIT 1
                """
                sprint_df = self.db.query(sprint_sql)
                if sprint_df.empty:
                    return None
                sprint = sprint_df.iloc[0]['sprint']

            # Get stories in the sprint
            sql = f"""
            SELECT
                id,
                title,
                state,
                story_points,
                created_date,
                closed_date,
                resolved_date
            FROM stories
            WHERE sprint = '{sprint}'
            ORDER BY created_date
            """
            df = self.db.query(sql)

            if df.empty:
                return None

            # Calculate total story points
            total_points = df['story_points'].fillna(0).sum()

            # Create a simple burndown based on state
            states_order = ['New', 'Active', 'Resolved', 'Closed']
            state_counts = df.groupby('state')['story_points'].sum().fillna(0)

            remaining_by_state = []
            remaining = total_points
            for state in states_order:
                if state in state_counts.index:
                    if state in ['Resolved', 'Closed']:
                        remaining -= state_counts[state]
                remaining_by_state.append(remaining)

            fig = go.Figure()

            # Ideal burndown (straight line from total to 0)
            fig.add_trace(go.Scatter(
                x=states_order,
                y=[total_points, total_points * 0.66, total_points * 0.33, 0],
                name='Ideal Burndown',
                mode='lines',
                line=dict(color='gray', dash='dash'),
            ))

            # Actual burndown
            fig.add_trace(go.Scatter(
                x=states_order,
                y=remaining_by_state,
                name='Actual Burndown',
                mode='lines+markers',
                line=dict(color='#1f77b4', width=3),
                marker=dict(size=10),
            ))

            fig.update_layout(
                title=f"Burndown Chart - {sprint}",
                xaxis_title="State",
                yaxis_title="Remaining Story Points",
                template="plotly_white",
                height=400,
                showlegend=True,
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1
                )
            )

            return fig

        except Exception as e:
            print(f"Error creating burndown chart: {str(e)}")
            return None

    def create_task_distribution_chart(self) -> Optional[go.Figure]:
        """
        Create pie chart showing task distribution by assignee.

        Returns:
            Plotly figure or None if no data
        """
        try:
            sql = """
            SELECT
                assigned_to,
                COUNT(*) as task_count
            FROM tasks
            WHERE assigned_to IS NOT NULL AND assigned_to != ''
            GROUP BY assigned_to
            ORDER BY task_count DESC
            LIMIT 10
            """
            df = self.db.query(sql)

            if df.empty:
                return None

            # Extract first name from email/full name
            df['name'] = df['assigned_to'].apply(lambda x: x.split('@')[0].split()[0] if '@' in x or ' ' in x else x)

            fig = go.Figure(data=[go.Pie(
                labels=df['name'],
                values=df['task_count'],
                hole=.3,
                textinfo='label+percent',
                marker=dict(colors=px.colors.qualitative.Set3)
            )])

            fig.update_layout(
                title="Task Distribution by Assignee",
                template="plotly_white",
                height=400,
                showlegend=True
            )

            return fig

        except Exception as e:
            print(f"Error creating task distribution chart: {str(e)}")
            return None

    def create_story_state_chart(self) -> Optional[go.Figure]:
        """
        Create stacked bar chart showing story states.

        Returns:
            Plotly figure or None if no data
        """
        try:
            sql = """
            SELECT
                state,
                COUNT(*) as count,
                SUM(story_points) as total_points
            FROM stories
            WHERE state IS NOT NULL
            GROUP BY state
            ORDER BY
                CASE state
                    WHEN 'New' THEN 1
                    WHEN 'Active' THEN 2
                    WHEN 'Resolved' THEN 3
                    WHEN 'Closed' THEN 4
                    ELSE 5
                END
            """
            df = self.db.query(sql)

            if df.empty:
                return None

            fig = go.Figure()

            colors = {
                'New': '#ff7f0e',
                'Active': '#1f77b4',
                'Resolved': '#2ca02c',
                'Closed': '#9467bd'
            }

            fig.add_trace(go.Bar(
                x=df['state'],
                y=df['count'],
                name='Story Count',
                text=df['count'],
                textposition='auto',
                marker_color=[colors.get(state, '#gray') for state in df['state']]
            ))

            fig.update_layout(
                title="User Stories by State",
                xaxis_title="State",
                yaxis_title="Count",
                template="plotly_white",
                height=350,
                showlegend=False
            )

            return fig

        except Exception as e:
            print(f"Error creating story state chart: {str(e)}")
            return None

    def create_risk_analysis_chart(self) -> Optional[go.Figure]:
        """
        Create chart showing high-risk stories.

        Returns:
            Plotly figure or None if no data
        """
        try:
            sql = """
            SELECT
                risk,
                COUNT(*) as count,
                SUM(story_points) as total_points
            FROM stories
            WHERE risk IS NOT NULL AND risk != ''
            GROUP BY risk
            ORDER BY
                CASE risk
                    WHEN 'High' THEN 1
                    WHEN 'Medium' THEN 2
                    WHEN 'Low' THEN 3
                    ELSE 4
                END
            """
            df = self.db.query(sql)

            if df.empty:
                return None

            colors = {
                'High': '#d62728',
                'Medium': '#ff7f0e',
                'Low': '#2ca02c'
            }

            fig = go.Figure()

            fig.add_trace(go.Bar(
                x=df['risk'],
                y=df['count'],
                name='Story Count',
                text=df['count'],
                textposition='auto',
                marker_color=[colors.get(risk, '#gray') for risk in df['risk']]
            ))

            fig.update_layout(
                title="Risk Analysis - Story Count by Risk Level",
                xaxis_title="Risk Level",
                yaxis_title="Story Count",
                template="plotly_white",
                height=350,
                showlegend=False
            )

            return fig

        except Exception as e:
            print(f"Error creating risk analysis chart: {str(e)}")
            return None


# Test function
if __name__ == "__main__":
    from data_sync import DataSyncAgent

    # Initialize
    db = DataSyncAgent()
    db.sync_from_csv()

    chart_gen = ChartGenerator(db)

    # Test chart generation
    print("Testing Chart Generation...")

    velocity_chart = chart_gen.create_velocity_chart()
    print(f"✓ Velocity chart: {'Generated' if velocity_chart else 'No data'}")

    overrun_chart = chart_gen.create_overrun_chart()
    print(f"✓ Overrun chart: {'Generated' if overrun_chart else 'No data'}")

    burndown_chart = chart_gen.create_burndown_chart()
    print(f"✓ Burndown chart: {'Generated' if burndown_chart else 'No data'}")

    task_dist_chart = chart_gen.create_task_distribution_chart()
    print(f"✓ Task distribution chart: {'Generated' if task_dist_chart else 'No data'}")

    story_state_chart = chart_gen.create_story_state_chart()
    print(f"✓ Story state chart: {'Generated' if story_state_chart else 'No data'}")

    risk_chart = chart_gen.create_risk_analysis_chart()
    print(f"✓ Risk analysis chart: {'Generated' if risk_chart else 'No data'}")
