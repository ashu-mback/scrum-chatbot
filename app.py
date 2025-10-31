"""
Scrum Assistant POC - Streamlit App
Simple chat interface for querying Azure DevOps data
"""
import streamlit as st
from agents.data_sync import DataSyncAgent
from agents.query_agent import QueryAgent
from create_workitems import ADOWorkItemCreator
import pandas as pd
import os
import subprocess

# Page config
st.set_page_config(
    page_title="Scrum Assistant POC",
    page_icon="🤖",
    layout="wide"
)

# Initialize session state
if "data_sync" not in st.session_state:
    st.session_state.data_sync = DataSyncAgent()
    # Try initial sync
    if st.session_state.data_sync.sync_from_csv():
        st.session_state.synced = True
    else:
        st.session_state.synced = False

if "query_agent" not in st.session_state:
    st.session_state.query_agent = QueryAgent(st.session_state.data_sync)

if "messages" not in st.session_state:
    st.session_state.messages = []

# Initialize ADO Work Item Creator
if "ado_creator" not in st.session_state:
    try:
        st.session_state.ado_creator = ADOWorkItemCreator()
        st.session_state.ado_enabled = True
    except ValueError:
        st.session_state.ado_creator = None
        st.session_state.ado_enabled = False

# Confirmation state for ADO writeback
if "writeback_pending" not in st.session_state:
    st.session_state.writeback_pending = None
if "writeback_confirmed_once" not in st.session_state:
    st.session_state.writeback_confirmed_once = False

# Sidebar
st.sidebar.title("📊 Scrum Assistant POC")
st.sidebar.markdown("---")

# Page Selection
page = st.sidebar.radio(
    "**Navigate**",
    ["🔍 Query Assistant", "✍️ Create Work Items"],
    index=0
)

st.sidebar.markdown("---")

# Stats (only show on Query Assistant page)
if page == "🔍 Query Assistant":
    st.sidebar.markdown("### 📈 Statistics")
    stats = st.session_state.data_sync.get_stats()
    col1, col2 = st.sidebar.columns(2)
    with col1:
        st.metric("📝 Tasks", stats["tasks"])
        st.metric("📋 Stories", stats["stories"])
    with col2:
        st.metric("🔗 Hierarchy", stats["hierarchy"])
        st.metric("🕐 Last Sync", stats["last_sync"])

    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🔄 Data Refresh")

    # Pipeline checkbox
    run_pipeline = st.sidebar.checkbox("🚀 Fetch Live data", value=False,
                                      help="This will run the pipeline to fetch latest data from Azure DevOps")

    if run_pipeline:
        st.sidebar.warning("⚠️ This will fetch data from Azure DevOps API")
        if st.sidebar.button("▶️ Run Pipeline", width='stretch', type="primary"):
            with st.spinner("Fetching data from Azure DevOps..."):
                try:
                    result = subprocess.run(
                        ["python", "fetch_ado_data.py"],
                        cwd=os.getcwd(),
                        capture_output=True,
                        text=True,
                        timeout=300  # 5 minute timeout
                    )

                    if result.returncode == 0:
                        st.sidebar.success("✓ Pipeline complete!")
                        # Auto-sync the new data
                        if st.session_state.data_sync.sync_from_csv():
                            st.sidebar.success("✓ Data synced to database!")
                            st.rerun()
                    else:
                        st.sidebar.error(f"✗ Pipeline failed: {result.stderr}")
                except subprocess.TimeoutExpired:
                    st.sidebar.error("✗ Pipeline timeout (>5 minutes)")
                except Exception as e:
                    st.sidebar.error(f"✗ Error: {str(e)}")

# Main content
if page == "🔍 Query Assistant":
    st.title("🤖 Scrum Query Assistant")
    st.caption("Ask me anything about your Azure DevOps work items")

    # Quick Queries Section
    with st.container():
        st.markdown("### ⚡ Quick Queries")
        st.caption("Click any button below to instantly execute common queries")

        quick_queries = [
            ("📊", "Show tasks with overruns", "primary"),
            ("👤", "Show tasks for Ashish", "secondary"),
            ("📋", "Show all stories", "secondary"),
            ("⚠️", "Show high risk stories", "primary"),
            ("📈", "Show sprint velocity", "secondary"),
            ("🌳", "Show hierarchy", "secondary")
        ]

        # First row - 3 columns
        col1, col2, col3 = st.columns(3)
        for idx, col in enumerate([col1, col2, col3]):
            if idx < len(quick_queries):
                icon, query, btn_type = quick_queries[idx]
                with col:
                    if st.button(f"{icon} {query}", key=f"quick_{query}", use_container_width=True, type=btn_type):
                        st.session_state.messages.append({"role": "user", "content": query})
                        result = st.session_state.query_agent.process_query(query)
                        st.session_state.messages.append({"role": "assistant", "content": result})
                        st.rerun()

        # Second row - 3 columns
        col4, col5, col6 = st.columns(3)
        for idx, col in enumerate([col4, col5, col6]):
            query_idx = idx + 3
            if query_idx < len(quick_queries):
                icon, query, btn_type = quick_queries[query_idx]
                with col:
                    if st.button(f"{icon} {query}", key=f"quick_{query}", use_container_width=True, type=btn_type):
                        st.session_state.messages.append({"role": "user", "content": query})
                        result = st.session_state.query_agent.process_query(query)
                        st.session_state.messages.append({"role": "assistant", "content": result})
                        st.rerun()

    st.markdown("---")

    # Show sync warning if no data
    if not st.session_state.synced:
        st.warning("⚠️ No data loaded. Run `python fetch_ado_data.py` first, then click 'Sync Data from CSV'")

    # Chat interface
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            if msg["role"] == "assistant":
                result = msg["content"]
                st.markdown(result["message"])

                # Show SQL if available
                if result.get("sql"):
                    with st.expander("🔍 View SQL Query"):
                        st.code(result["sql"], language="sql")

                # Show data table if available
                if result.get("data") is not None and not result["data"].empty:
                    st.dataframe(result["data"], use_container_width=True, height=400)
            else:
                st.markdown(msg["content"])

    # Chat input
    if prompt := st.chat_input("Ask about tasks, stories, or sprints..."):
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})

        # Process query
        with st.spinner("Thinking..."):
            result = st.session_state.query_agent.process_query(prompt)

        # Add assistant response
        st.session_state.messages.append({"role": "assistant", "content": result})

        # Rerun to show new messages
        st.rerun()

# ============================================================================
# CREATE WORK ITEMS PAGE
# ============================================================================
elif page == "✍️ Create Work Items":
    st.title("✍️ Create Work Items in Azure DevOps")
    st.caption("Create User Stories under Features or Tasks under User Stories")

    # Check if ADO is enabled
    if not st.session_state.ado_enabled:
        st.error("⚠️ **ADO Writeback is disabled**")
        st.info("To enable work item creation, please set the `AZURE_DEVOPS_PAT` environment variable with your Personal Access Token.")
        st.stop()

    # Double Confirmation for ADO Writeback
    if st.session_state.writeback_pending is not None:
        pending = st.session_state.writeback_pending

        st.warning("⚠️ **WRITEBACK TO AZURE DEVOPS**")

        # Display what will be created
        if pending["type"] == "story":
            st.info(f"""
**Creating User Story:**
- Feature: {pending['feature_title']}
- Title: {pending['title']}
- Description: {pending['description'][:100]}...
- Area: {pending['area_path']}
- Iteration: {pending['iteration_path']}
- Effort: {pending['estimated_effort']} hrs
            """)
        else:  # task
            st.info(f"""
**Creating Task:**
- User Story: {pending['story_title']}
- Title: {pending['title']}
- Description: {pending['description'][:100]}...
- Area: {pending['area_path']}
- Iteration: {pending['iteration_path']}
            """)

        # First confirmation
        if not st.session_state.writeback_confirmed_once:
            st.error("🚨 **FIRST CONFIRMATION REQUIRED**")
            st.write("This action will write data to Azure DevOps. Are you sure?")

            col_yes1, col_no1, _ = st.columns([1, 1, 4])
            with col_yes1:
                if st.button("✅ Yes, Continue", key="confirm_1", type="primary"):
                    st.session_state.writeback_confirmed_once = True
                    st.rerun()
            with col_no1:
                if st.button("❌ Cancel", key="cancel_1"):
                    st.session_state.writeback_pending = None
                    st.session_state.writeback_confirmed_once = False
                    st.rerun()

        # Second confirmation
        else:
            st.error("🚨🚨 **FINAL CONFIRMATION REQUIRED**")
            st.write("**This is your LAST CHANCE to cancel.** Proceeding will create a work item in Azure DevOps.")
            st.write("**Are you absolutely sure you want to proceed?**")

            col_yes2, col_no2, _ = st.columns([1, 1, 4])
            with col_yes2:
                if st.button("✅ YES, CREATE IT", key="confirm_2", type="primary"):
                    # Execute the writeback
                    with st.spinner("Creating work item in Azure DevOps..."):
                        if pending["type"] == "story":
                            # Find parent feature
                            feature = st.session_state.ado_creator.find_work_item_by_title("Feature", pending["feature_title"])
                            if not feature:
                                st.error(f"❌ Feature '{pending['feature_title']}' not found!")
                            else:
                                result = st.session_state.ado_creator.create_user_story_under_feature(
                                    parent_feature_id=feature["id"],
                                    title=pending["title"],
                                    area_path=pending["area_path"],
                                    iteration_path=pending["iteration_path"],
                                    scheduled_start=pending["scheduled_start"],
                                    scheduled_end=pending["scheduled_end"],
                                    estimated_effort=pending["estimated_effort"],
                                    current_status=pending["current_status"],
                                    description=pending["description"],
                                    assigned_to=pending.get("assigned_to"),
                                    story_points=pending.get("story_points"),
                                    priority=pending["priority"]
                                )
                                if result["success"]:
                                    st.success(f"✅ User Story #{result['id']} created successfully!")
                                    st.write(f"**URL:** {result['url']}")
                                else:
                                    st.error(f"❌ Failed to create story: {result.get('error', 'Unknown error')}")

                        else:  # task
                            # Find parent user story
                            story = st.session_state.ado_creator.find_work_item_by_title("User Story", pending["story_title"])
                            if not story:
                                st.error(f"❌ User Story '{pending['story_title']}' not found!")
                            else:
                                result = st.session_state.ado_creator.create_task_under_user_story(
                                    parent_story_id=story["id"],
                                    title=pending["title"],
                                    area_path=pending["area_path"],
                                    iteration_path=pending["iteration_path"],
                                    description=pending["description"],
                                    assigned_to=pending.get("assigned_to"),
                                    original_estimate=pending.get("original_estimate"),
                                    remaining_work=pending.get("remaining_work"),
                                    priority=pending["priority"],
                                    activity=pending["activity"]
                                )
                                if result["success"]:
                                    st.success(f"✅ Task #{result['id']} created successfully!")
                                    st.write(f"**URL:** {result['url']}")
                                else:
                                    st.error(f"❌ Failed to create task: {result.get('error', 'Unknown error')}")

                    # Clear pending state
                    st.session_state.writeback_pending = None
                    st.session_state.writeback_confirmed_once = False

            with col_no2:
                if st.button("❌ CANCEL", key="cancel_2"):
                    st.session_state.writeback_pending = None
                    st.session_state.writeback_confirmed_once = False
                    st.success("✅ Writeback cancelled")
                    st.rerun()

        st.markdown("---")

    # Create Work Items Forms (only show if no pending writeback)
    else:
        # Tabs for better organization
        tab1, tab2 = st.tabs(["📋 Create User Story", "✅ Create Task"])

        with tab1:
            st.markdown("### Create User Story under Feature")

            with st.form("create_story_form", clear_on_submit=False):
                col1, col2 = st.columns([2, 1])

                with col1:
                    feature_title = st.text_input("🔍 Parent Feature Title*",
                                                 help="Search for feature by title (partial match supported)",
                                                 placeholder="e.g., Authentication System")
                    story_title = st.text_input("📝 Story Title*",
                                               placeholder="e.g., Implement OAuth 2.0 login")

                with col2:
                    priority = st.selectbox("⚡ Priority", [1, 2, 3, 4], index=1,
                                          format_func=lambda x: f"P{x} - {'Critical' if x==1 else 'High' if x==2 else 'Medium' if x==3 else 'Low'}")
                    current_status = st.selectbox("📊 Status",
                                                 ["On track", "At risk", "Blocked", "Completed"],
                                                 index=0)

                description = st.text_area("📄 Description", height=100,
                                         placeholder="Detailed description of the user story...")

                st.markdown("#### 📍 Organization")
                col3, col4 = st.columns(2)
                with col3:
                    area_path = st.text_input("Area Path", value="Product Team\\Product Team - 2025")
                with col4:
                    iteration_path = st.text_input("Iteration Path", value="Product Team\\Sprint 2025_5")

                st.markdown("#### 📅 Schedule & Effort")
                col5, col6 = st.columns(2)
                with col5:
                    scheduled_start = st.text_input("Start Date", value="10/25/2025 9:00 AM",
                                                   help="Format: MM/DD/YYYY HH:MM AM/PM")
                    estimated_effort = st.number_input("Estimated Effort (hrs)", value=8.0, min_value=0.0, step=0.5)
                with col6:
                    scheduled_end = st.text_input("End Date", value="10/31/2025 5:00 PM",
                                                 help="Format: MM/DD/YYYY HH:MM AM/PM")
                    story_points = st.number_input("Story Points", value=0.0, min_value=0.0, step=0.5)

                st.markdown("#### 👤 Assignment")
                assigned_to = st.text_input("Assigned To (optional)",
                                          placeholder="email@example.com")

                submitted = st.form_submit_button("✅ Create User Story", type="primary", width='stretch')

                if submitted:
                    if not feature_title or not story_title:
                        st.error("❌ Please fill in required fields: Feature Title and Story Title")
                    else:
                        st.session_state.writeback_pending = {
                            "type": "story",
                            "feature_title": feature_title,
                            "title": story_title,
                            "description": description,
                            "area_path": area_path,
                            "iteration_path": iteration_path,
                            "scheduled_start": scheduled_start,
                            "scheduled_end": scheduled_end,
                            "estimated_effort": estimated_effort,
                            "story_points": story_points if story_points > 0 else None,
                            "current_status": current_status,
                            "priority": priority,
                            "assigned_to": assigned_to if assigned_to else None
                        }
                        st.session_state.writeback_confirmed_once = False
                        st.rerun()

        with tab2:
            st.markdown("### Create Task under User Story")

            with st.form("create_task_form", clear_on_submit=False):
                col1, col2 = st.columns([2, 1])

                with col1:
                    story_title_search = st.text_input("🔍 Parent User Story Title*",
                                                      help="Search for user story by title (partial match supported)",
                                                      placeholder="e.g., Implement OAuth 2.0")
                    task_title = st.text_input("📝 Task Title*",
                                              placeholder="e.g., Configure OAuth provider settings")

                with col2:
                    task_priority = st.selectbox("⚡ Priority", [1, 2, 3, 4], index=1, key="task_priority",
                                                format_func=lambda x: f"P{x} - {'Critical' if x==1 else 'High' if x==2 else 'Medium' if x==3 else 'Low'}")
                    activity = st.selectbox("🎯 Activity",
                                          ["Development", "Testing", "Documentation", "Design", "Deployment"],
                                          index=0)

                task_description = st.text_area("📄 Description", height=100,
                                              placeholder="Detailed description of the task...")

                st.markdown("#### 📍 Organization")
                col3, col4 = st.columns(2)
                with col3:
                    task_area_path = st.text_input("Area Path", value="Product Team\\Product Team - 2025", key="task_area")
                with col4:
                    task_iteration_path = st.text_input("Iteration Path", value="Product Team\\Sprint 2025_5", key="task_iteration")

                st.markdown("#### ⏱️ Time Estimates")
                col5, col6 = st.columns(2)
                with col5:
                    original_estimate = st.number_input("Original Estimate (hrs)", value=0.0, min_value=0.0, step=0.5)
                with col6:
                    remaining_work = st.number_input("Remaining Work (hrs)", value=0.0, min_value=0.0, step=0.5)

                st.markdown("#### 👤 Assignment")
                task_assigned_to = st.text_input("Assigned To (optional)",
                                               placeholder="email@example.com", key="task_assigned")

                task_submitted = st.form_submit_button("✅ Create Task", type="primary", width='stretch')

                if task_submitted:
                    if not story_title_search or not task_title:
                        st.error("❌ Please fill in required fields: User Story Title and Task Title")
                    else:
                        st.session_state.writeback_pending = {
                            "type": "task",
                            "story_title": story_title_search,
                            "title": task_title,
                            "description": task_description,
                            "area_path": task_area_path,
                            "iteration_path": task_iteration_path,
                            "original_estimate": original_estimate if original_estimate > 0 else None,
                            "remaining_work": remaining_work if remaining_work > 0 else None,
                            "activity": activity,
                            "priority": task_priority,
                            "assigned_to": task_assigned_to if task_assigned_to else None
                        }
                        st.session_state.writeback_confirmed_once = False
                        st.rerun()

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: gray; font-size: 12px;'>
    <p>Scrum Assistant</p>
</div>
""", unsafe_allow_html=True)
