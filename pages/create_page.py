"""
Create Work Items Page
Forms for creating user stories and tasks in Azure DevOps
"""
import streamlit as st


def render_create_page(ado_creator):
    """
    Render create work items page with forms for stories and tasks.

    Args:
        ado_creator: ADOWorkItemCreator instance
    """
    st.title("✍️ Create Work Items in Azure DevOps")
    st.caption("Create User Stories under Features or Tasks under User Stories")

    # Check if ADO is enabled
    if not ado_creator:
        st.error("⚠️ **ADO Writeback is disabled**")
        st.info("To enable work item creation, please set the `AZURE_DEVOPS_PAT` environment variable with your Personal Access Token.")
        st.stop()

    # Double Confirmation for ADO Writeback
    if st.session_state.writeback_pending is not None:
        _handle_writeback_confirmation(ado_creator)
    else:
        _render_creation_forms()


def _handle_writeback_confirmation(ado_creator):
    """Handle the double confirmation workflow for ADO writeback"""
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
                _execute_writeback(ado_creator, pending)

        with col_no2:
            if st.button("❌ CANCEL", key="cancel_2"):
                st.session_state.writeback_pending = None
                st.session_state.writeback_confirmed_once = False
                st.success("✅ Writeback cancelled")
                st.rerun()

    st.markdown("---")


def _execute_writeback(ado_creator, pending):
    """Execute the actual writeback to Azure DevOps"""
    with st.spinner("Creating work item in Azure DevOps..."):
        if pending["type"] == "story":
            # Find parent feature
            feature = ado_creator.find_work_item_by_title("Feature", pending["feature_title"])
            if not feature:
                st.error(f"❌ Feature '{pending['feature_title']}' not found!")
            else:
                result = ado_creator.create_user_story_under_feature(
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
            story = ado_creator.find_work_item_by_title("User Story", pending["story_title"])
            if not story:
                st.error(f"❌ User Story '{pending['story_title']}' not found!")
            else:
                result = ado_creator.create_task_under_user_story(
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


def _render_creation_forms():
    """Render the forms for creating stories and tasks"""
    # Tabs for better organization
    tab1, tab2 = st.tabs(["📋 Create User Story", "✅ Create Task"])

    with tab1:
        _render_story_form()

    with tab2:
        _render_task_form()


def _render_story_form():
    """Render the user story creation form"""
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

        submitted = st.form_submit_button("✅ Create User Story", type="primary", use_container_width=True)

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


def _render_task_form():
    """Render the task creation form"""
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

        task_submitted = st.form_submit_button("✅ Create Task", type="primary", use_container_width=True)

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
