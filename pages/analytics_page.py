"""
Analytics Page
Displays charts and analytics for sprint velocity, burndown, and overruns
"""
import streamlit as st
from agents.charts import ChartGenerator


def render_analytics_page(data_sync_agent):
    """
    Render analytics page with charts.

    Args:
        data_sync_agent: DataSyncAgent instance
    """
    st.title("📊 Analytics Dashboard")
    st.markdown("---")

    # Initialize chart generator
    if "chart_gen" not in st.session_state:
        st.session_state.chart_gen = ChartGenerator(data_sync_agent)

    chart_gen = st.session_state.chart_gen

    # Create tabs for different analytics
    tab1, tab2, tab3, tab4 = st.tabs(["📈 Velocity", "🔥 Burndown", "⚠️ Overruns", "📊 Distribution"])

    # Tab 1: Velocity Trends
    with tab1:
        st.subheader("Sprint Velocity Trends")
        st.markdown("Track story points and story count completed per sprint")

        velocity_chart = chart_gen.create_velocity_chart()
        if velocity_chart:
            st.plotly_chart(velocity_chart, use_container_width=True)
        else:
            st.info("No velocity data available. Ensure stories have sprint and story_points data.")

        # Show story state breakdown
        st.markdown("---")
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Stories by State")
            story_state_chart = chart_gen.create_story_state_chart()
            if story_state_chart:
                st.plotly_chart(story_state_chart, use_container_width=True)
            else:
                st.info("No story state data available.")

        with col2:
            st.subheader("Risk Analysis")
            risk_chart = chart_gen.create_risk_analysis_chart()
            if risk_chart:
                st.plotly_chart(risk_chart, use_container_width=True)
            else:
                st.info("No risk data available.")

    # Tab 2: Burndown
    with tab2:
        st.subheader("Sprint Burndown")
        st.markdown("Track remaining work across sprint states")

        # Sprint selector
        sprints_sql = """
        SELECT DISTINCT sprint
        FROM stories
        WHERE sprint IS NOT NULL AND sprint != ''
        ORDER BY sprint DESC
        LIMIT 10
        """
        sprints_df = data_sync_agent.query(sprints_sql)

        if not sprints_df.empty:
            selected_sprint = st.selectbox(
                "Select Sprint",
                options=sprints_df['sprint'].tolist(),
                index=0
            )

            burndown_chart = chart_gen.create_burndown_chart(selected_sprint)
            if burndown_chart:
                st.plotly_chart(burndown_chart, use_container_width=True)

                # Show sprint summary
                st.markdown("---")
                st.subheader("Sprint Summary")

                sprint_sql = f"""
                SELECT
                    COUNT(*) as total_stories,
                    SUM(CASE WHEN state = 'Closed' THEN 1 ELSE 0 END) as completed,
                    SUM(story_points) as total_points,
                    SUM(CASE WHEN state = 'Closed' THEN story_points ELSE 0 END) as completed_points
                FROM stories
                WHERE sprint = '{selected_sprint}'
                """
                sprint_summary = data_sync_agent.query(sprint_sql)

                if not sprint_summary.empty:
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Total Stories", int(sprint_summary.iloc[0]['total_stories']))
                    with col2:
                        st.metric("Completed", int(sprint_summary.iloc[0]['completed']))
                    with col3:
                        st.metric("Total Points", int(sprint_summary.iloc[0]['total_points']))
                    with col4:
                        st.metric("Completed Points", int(sprint_summary.iloc[0]['completed_points']))
            else:
                st.info("No burndown data available for this sprint.")
        else:
            st.info("No sprint data available.")

    # Tab 3: Overruns
    with tab3:
        st.subheader("Task Overruns Analysis")
        st.markdown("Identify tasks that exceeded their original estimates")

        overrun_chart = chart_gen.create_overrun_chart()
        if overrun_chart:
            st.plotly_chart(overrun_chart, use_container_width=True)

            # Show overrun statistics
            st.markdown("---")
            st.subheader("Overrun Statistics")

            overrun_sql = """
            SELECT
                COUNT(*) as total_overrun_tasks,
                SUM(completed_work - original_estimate) as total_overrun_hours,
                AVG(completed_work - original_estimate) as avg_overrun_hours,
                MAX(completed_work - original_estimate) as max_overrun_hours
            FROM tasks
            WHERE completed_work > original_estimate AND original_estimate > 0
            """
            overrun_stats = data_sync_agent.query(overrun_sql)

            if not overrun_stats.empty:
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Tasks with Overrun", int(overrun_stats.iloc[0]['total_overrun_tasks']))
                with col2:
                    st.metric("Total Overrun (hrs)", f"{overrun_stats.iloc[0]['total_overrun_hours']:.1f}")
                with col3:
                    st.metric("Avg Overrun (hrs)", f"{overrun_stats.iloc[0]['avg_overrun_hours']:.1f}")
                with col4:
                    st.metric("Max Overrun (hrs)", f"{overrun_stats.iloc[0]['max_overrun_hours']:.1f}")

            # Show detailed table
            with st.expander("📋 View Detailed Overrun Data"):
                overrun_detail_sql = """
                SELECT
                    task_title,
                    assigned_to,
                    original_estimate,
                    completed_work,
                    (completed_work - original_estimate) as overrun,
                    user_story_title,
                    sprint
                FROM tasks
                WHERE completed_work > original_estimate AND original_estimate > 0
                ORDER BY overrun DESC
                """
                overrun_detail = data_sync_agent.query(overrun_detail_sql)
                if not overrun_detail.empty:
                    st.dataframe(overrun_detail, use_container_width=True)
        else:
            st.info("No overrun data available.")

    # Tab 4: Distribution
    with tab4:
        st.subheader("Work Distribution")
        st.markdown("Analyze how work is distributed across team members")

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Task Distribution")
            task_dist_chart = chart_gen.create_task_distribution_chart()
            if task_dist_chart:
                st.plotly_chart(task_dist_chart, use_container_width=True)
            else:
                st.info("No task distribution data available.")

        with col2:
            st.subheader("Workload by Assignee")
            workload_sql = """
            SELECT
                assigned_to,
                COUNT(*) as task_count,
                SUM(original_estimate) as estimated_hours,
                SUM(completed_work) as completed_hours,
                SUM(remaining_work) as remaining_hours
            FROM tasks
            WHERE assigned_to IS NOT NULL AND assigned_to != ''
            GROUP BY assigned_to
            ORDER BY task_count DESC
            LIMIT 10
            """
            workload_df = data_sync_agent.query(workload_sql)

            if not workload_df.empty:
                # Display as table
                st.dataframe(
                    workload_df.style.format({
                        'estimated_hours': '{:.1f}',
                        'completed_hours': '{:.1f}',
                        'remaining_hours': '{:.1f}'
                    }),
                    use_container_width=True
                )
            else:
                st.info("No workload data available.")

    # Refresh button
    st.markdown("---")
    if st.button("🔄 Refresh Analytics", type="primary"):
        st.rerun()
