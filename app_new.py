"""
Scrum Assistant POC - Main Application
Modular architecture with NLU, Charts, and Analytics
"""
import streamlit as st
import os
import subprocess

# Import agents
from agents import DataSyncAgent, QueryAgent, ChartGenerator, NLUEngine, NLU_IMPORT_ERROR

# Import pages
from pages import render_query_page, render_create_page, render_analytics_page

# Import work item creator
from create_workitems import ADOWorkItemCreator

# Page config
st.set_page_config(
    page_title="Scrum Assistant POC",
    page_icon="🤖",
    layout="wide"
)

# ============================================================================
# INITIALIZATION
# ============================================================================

def initialize_session_state():
    """Initialize all session state variables"""
    # Data sync agent
    if "data_sync" not in st.session_state:
        st.session_state.data_sync = DataSyncAgent()
        if st.session_state.data_sync.sync_from_csv():
            st.session_state.synced = True
        else:
            st.session_state.synced = False

    # NLU Engine (REQUIRED - pattern matching has been removed)
    if "nlu_engine" not in st.session_state:
        try:
            if not NLUEngine:
                st.error("❌ **NLU Engine module failed to load**")
                st.error(f"**Import Error:** `{NLU_IMPORT_ERROR}`")

                # Determine what's missing
                if "langchain_openai" in NLU_IMPORT_ERROR:
                    st.warning("**Missing package:** `langchain-openai`")
                    st.code("uv pip install langchain-openai", language="bash")
                elif "langchain" in NLU_IMPORT_ERROR:
                    st.warning("**Missing package:** `langchain`")
                    st.code("uv pip install langchain", language="bash")
                else:
                    st.warning("**Missing NLU dependencies**")
                    st.code("uv pip install -r requirements.txt", language="bash")

                st.info("""
**Quick Fix:**
1. Activate your environment: `scrum_env\\Scripts\\activate`
2. Install missing packages: `uv pip install -r requirements.txt`
3. Restart this app: `streamlit run app_new.py`
                """)
                st.stop()

            st.session_state.nlu_engine = NLUEngine()

        except ValueError as e:
            st.error(f"❌ NLU Engine configuration error: {str(e)}")
            st.info("""
**NLU is required for this version.**

Please configure Azure OpenAI credentials in `.streamlit/secrets.toml`:

```toml
[azure]
endpoint = "https://your-resource.openai.azure.com/"
api_key = "your-api-key"
api_version = "2024-02-01"
model_name = "gpt-4o"
```

See `CONFIG_GUIDE.md` or `QUICK_CONFIG.md` for details.
            """)
            st.stop()

        except Exception as e:
            st.error(f"❌ NLU initialization failed: {str(e)}")
            st.stop()

    # Query agent with NLU (required)
    if "query_agent" not in st.session_state:
        st.session_state.query_agent = QueryAgent(
            st.session_state.data_sync,
            nlu_engine=st.session_state.nlu_engine
        )

    # Chat messages
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # ADO Work Item Creator
    if "ado_creator" not in st.session_state:
        try:
            st.session_state.ado_creator = ADOWorkItemCreator()
            st.session_state.ado_enabled = True
        except ValueError:
            st.session_state.ado_creator = None
            st.session_state.ado_enabled = False

    # Writeback confirmation state
    if "writeback_pending" not in st.session_state:
        st.session_state.writeback_pending = None
    if "writeback_confirmed_once" not in st.session_state:
        st.session_state.writeback_confirmed_once = False


def render_sidebar():
    """Render sidebar with navigation and stats"""
    st.sidebar.title("📊 Scrum Assistant POC")
    st.sidebar.markdown("---")

    # Page Selection
    page = st.sidebar.radio(
        "**Navigate**",
        ["🔍 Query Assistant", "📊 Analytics Dashboard", "✍️ Create Work Items"],
        index=0
    )

    st.sidebar.markdown("---")

    # Show stats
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

    # Data refresh controls
    render_data_refresh_controls()

    return page


def render_data_refresh_controls():
    """Render data refresh controls in sidebar"""
    st.sidebar.markdown("### 🔄 Data Refresh")

    # Manual sync button
    if st.sidebar.button("🔄 Sync Data from CSV", use_container_width=True):
        with st.spinner("Syncing data from CSV..."):
            if st.session_state.data_sync.sync_from_csv():
                st.sidebar.success("✓ Data synced successfully!")
                st.rerun()
            else:
                st.sidebar.error("✗ Sync failed")

    # Pipeline checkbox
    run_pipeline = st.sidebar.checkbox(
        "🚀 Fetch Live data",
        value=False,
        help="This will run the pipeline to fetch latest data from Azure DevOps"
    )

    if run_pipeline:
        st.sidebar.warning("⚠️ This will fetch data from Azure DevOps API")
        if st.sidebar.button("▶️ Run Pipeline", use_container_width=True, type="primary"):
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


# ============================================================================
# MAIN APP
# ============================================================================

def main():
    """Main application entry point"""
    # Initialize
    initialize_session_state()

    # Render sidebar and get selected page
    page = render_sidebar()

    # Route to appropriate page
    if page == "🔍 Query Assistant":
        render_query_page(
            st.session_state.query_agent,
            st.session_state.data_sync
        )

    elif page == "📊 Analytics Dashboard":
        render_analytics_page(st.session_state.data_sync)

    elif page == "✍️ Create Work Items":
        render_create_page(st.session_state.ado_creator)

    # Footer
    # st.markdown("---")
    # st.markdown("""
    # <div style='text-align: center; color: gray; font-size: 12px;'>
    #     <p>Scrum Assistant POC - Enhanced with NLU & Analytics</p>
    # </div>
    # """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
