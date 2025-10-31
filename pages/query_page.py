"""
Query Page
Chat interface for querying Azure DevOps work items
"""
import streamlit as st


def render_query_page(query_agent, data_sync_agent):
    """
    Render query assistant page with chat interface.

    Args:
        query_agent: QueryAgent instance
        data_sync_agent: DataSyncAgent instance
    """
    st.title("🤖 Scrum Query Assistant")
    st.caption("Ask me anything about your Azure DevOps work items")

    # Show NLU status
    # if hasattr(query_agent, 'nlu') and query_agent.nlu:
    #     st.sidebar.success("✨ NLU Enabled")
    #     st.sidebar.caption("Using Azure OpenAI for natural language understanding")
    # else:
    #     st.sidebar.info("🔤 Pattern Matching")
    #     st.sidebar.caption("Using pattern-based query matching")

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
                        result = query_agent.process_query(query)
                        st.session_state.messages.append({"role": "assistant", "content": result})
                        st.rerun()

        # Second row - 3 columns
        col4, col5, col6 = st.columns(3)
        for idx, col in enumerate([col4, col5, col6]):
            query_idx = idx + 3
            if query_idx < len(quick_queries):
                icon, query, btn_type = quick_queries[query_idx]
                with col:
                    if st.button(f"{icon} {query}", key=f"quick_{query}_row2", use_container_width=True, type=btn_type):
                        st.session_state.messages.append({"role": "user", "content": query})
                        result = query_agent.process_query(query)
                        st.session_state.messages.append({"role": "assistant", "content": result})
                        st.rerun()

    st.markdown("---")

    # Show sync warning if no data
    if not st.session_state.get("synced", False):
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

                # Show thinking steps at bottom
                if result.get("thinking_steps"):
                    with st.expander("🧠 Thinking Steps"):
                        for step_key in sorted(result["thinking_steps"].keys()):
                            st.markdown(result["thinking_steps"][step_key])
            else:
                st.markdown(msg["content"])

    # Chat input
    if prompt := st.chat_input("Ask about tasks, stories, or sprints..."):
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})

        # Process query
        with st.spinner("Thinking..."):
            result = query_agent.process_query(prompt)

        # Add assistant response
        st.session_state.messages.append({"role": "assistant", "content": result})

        # Rerun to show new messages
        st.rerun()
