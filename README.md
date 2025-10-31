# Scrum Assistant POC

A proof-of-concept chatbot for querying and managing Azure DevOps work items with a simple Streamlit interface.

## 🎯 Overview

This POC provides an AI-powered assistant for Scrum teams to:
- **Query** Azure DevOps data using natural language patterns
- **Create** user stories and tasks directly in Azure DevOps
- **Analyze** sprint velocity, task overruns, and team performance
- **Sync** live data from Azure DevOps or work with CSV snapshots

## 🏗️ Architecture

```
┌────────────────────────────────────────────────────────┐
│              Streamlit App (app.py)                    │
│  ┌─────────────────┐        ┌────────────────────┐   │
│  │ Query Assistant │        │ Create Work Items  │   │
│  └─────────────────┘        └────────────────────┘   │
└────────────────────────────────────────────────────────┘
                    │                      │
        ┌───────────┴──────────┐          │
        │                      │          │
        ▼                      ▼          ▼
┌──────────────┐      ┌─────────────────────────┐
│ QueryAgent   │      │   ADOWorkItemCreator    │
│(query_agent) │      │  (create_workitems.py)  │
└──────────────┘      └─────────────────────────┘
        │                      │
        │                      │
        ▼                      ▼
┌──────────────┐      ┌─────────────────────────┐
│DataSyncAgent │      │    Azure DevOps API     │
│(data_sync.py)│      │   (REST API v7.0)       │
└──────────────┘      └─────────────────────────┘
        │
        ▼
┌──────────────┐      ┌─────────────────────────┐
│   DuckDB     │◄─────│  CSV Data Files         │
│(scrum.duckdb)│      │  - tasks.csv            │
└──────────────┘      │  - stories.csv          │
                      │  - hierarchy.csv        │
                      └─────────────────────────┘
```

---

## 📁 Project Structure

```
poc/
├── app.py                         # Main Streamlit application
├── fetch_ado_data.py              # Azure DevOps data fetcher
├── create_workitems.py            # ADO work item creator
├── agents/
│   ├── __init__.py
│   ├── data_sync.py               # CSV → DuckDB synchronization
│   └── query_agent.py             # Pattern-based query handler
├── data/
│   ├── tasks.csv                  # Latest tasks snapshot
│   ├── stories.csv                # Latest stories snapshot
│   ├── hierarchy.csv              # Epic→Feature→Story hierarchy
│   └── scrum.duckdb               # DuckDB database
├── requirements.txt               # Python dependencies
└── README.md                      # This file
```

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

**Required Packages:**
- `streamlit` - Web UI framework
- `duckdb` - In-memory SQL database
- `pandas` - Data manipulation
- `requests` - HTTP client for Azure DevOps API

### 2. Configure Azure DevOps (Optional)

For creating work items and fetching live data, set environment variables:

```bash
export AZURE_DEVOPS_ORG="your-org-name"
export AZURE_DEVOPS_PROJECT="your-project-name"
export AZURE_DEVOPS_PAT="your-personal-access-token"
```

Or update the configuration in `create_workitems.py` and `fetch_ado_data.py`.

### 3. Fetch Data from Azure DevOps

```bash
python fetch_ado_data.py
```

This generates timestamped CSV files and copies them to the `data/` folder.

### 4. Run the Application

```bash
streamlit run app.py
```

Visit: **http://localhost:8501**

---

## 🔍 Components

### 1. app.py - Main Application

**Purpose:** Streamlit web interface with two main pages

**Features:**
- 🔍 **Query Assistant**: Chat interface for querying work items
- ✍️ **Create Work Items**: Form-based interface for creating stories/tasks
- 📊 **Statistics Dashboard**: Real-time metrics (tasks, stories, hierarchy)
- 🔄 **Data Sync**: Manual sync and live data fetch

**Key Functions:**
- Multi-page navigation
- Session state management
- ADO writeback confirmation workflow
- Real-time statistics display

---

### 2. agents/data_sync.py - DataSyncAgent

**Purpose:** Load CSV snapshots into DuckDB for fast SQL queries

**Key Methods:**

| Method | Description |
|--------|-------------|
| `__init__(db_path)` | Initialize DuckDB connection |
| `sync_from_csv()` | Load CSVs into DuckDB tables |
| `query(sql)` | Execute SQL query, return DataFrame |
| `get_stats()` | Get count of tasks, stories, hierarchy |
| `close()` | Close database connection |

**Database Schema:**

#### Tasks Table
```sql
CREATE TABLE tasks (
    epic_id, epic_title,
    feature_id, feature_title,
    user_story_id, user_story_title,
    task_id PRIMARY KEY, task_title,
    state, assigned_to, sprint,
    original_estimate, remaining_work, completed_work,
    priority, activity, created_date, ...
)
```

#### Stories Table
```sql
CREATE TABLE stories (
    id PRIMARY KEY, title, state, assigned_to,
    sprint, story_points, priority,
    original_estimate, remaining_work, completed_work,
    risk, value_area, tags, ...
)
```

#### Hierarchy Table
```sql
CREATE TABLE hierarchy (
    epic_id, epic_title, epic_state,
    feature_id, feature_title, feature_state,
    story_id PRIMARY KEY, story_title, story_state,
    story_assigned_to, area_path, iteration_path, ...
)
```

**Usage Example:**
```python
from agents.data_sync import DataSyncAgent

db = DataSyncAgent()
db.sync_from_csv()

# Query tasks
result = db.query("SELECT * FROM tasks WHERE assigned_to LIKE '%Ashish%'")
print(result)
```

---

### 3. agents/query_agent.py - QueryAgent

**Purpose:** Pattern-based query handler (no LLM required for POC)

**Supported Query Patterns:**

| Pattern | Example Query | Generated SQL |
|---------|---------------|---------------|
| **Overruns** | "tasks with overruns" | `WHERE completed_work > original_estimate` |
| **By Assignee** | "tasks for Ashish" | `WHERE assigned_to LIKE '%Ashish%'` |
| **High Risk** | "high risk stories" | `WHERE risk LIKE '%High%'` |
| **Sprint Velocity** | "sprint velocity" | `GROUP BY sprint, SUM(story_points)` |
| **In Progress** | "tasks in progress" | `WHERE state = 'Active'` |
| **By State** | "new stories" | `WHERE state = 'New'` |
| **Hierarchy** | "show hierarchy" | Joins epic→feature→story |

**Key Methods:**

| Method | Description |
|--------|-------------|
| `process_query(user_input)` | Parse input, execute query, return results |
| `_query_tasks_with_overruns()` | Find tasks exceeding estimates |
| `_query_tasks_by_assignee(name)` | Filter tasks by person |
| `_query_high_risk_stories()` | Get high-risk stories |
| `_query_sprint_velocity()` | Calculate velocity by sprint |
| `_show_help()` | Display available patterns |

**Usage Example:**
```python
from agents.query_agent import QueryAgent

query_agent = QueryAgent(data_sync_agent)

# Pattern matching
result = query_agent.process_query("Show tasks for Ashish")

print(result["message"])  # "Found 15 tasks for Ashish"
print(result["data"])     # DataFrame with results
print(result["sql"])      # SQL query used
```

---

### 4. create_workitems.py - ADOWorkItemCreator

**Purpose:** Create user stories and tasks in Azure DevOps via REST API

**Key Features:**
- Create user stories under features
- Create tasks under user stories
- Search for features by title
- Verify Azure DevOps connectivity
- Handle custom fields (Scheduled Start/End, Estimated Effort, Current Status)

**Key Methods:**

| Method | Description |
|--------|-------------|
| `find_feature_by_title(title)` | Search features using WIQL |
| `create_user_story(...)` | Create story under feature |
| `create_task(...)` | Create task under story |
| `verify_connection()` | Test ADO connection |
| `_convert_datetime(date_str)` | Convert to ISO 8601 format |

**Usage Example:**
```python
from create_workitems import ADOWorkItemCreator

creator = ADOWorkItemCreator(
    organization="Ops-Analytics",
    project="Product Team",
    pat="your-personal-access-token"
)

# Find feature
feature = creator.find_feature_by_title("My Feature")

# Create user story
story = creator.create_user_story(
    parent_feature_id=feature['id'],
    title="Implement login page",
    area_path="Product Team\\Product Team - 2025",
    iteration_path="Product Team\\Sprint 2025_5",
    scheduled_start="10/20/2025 9:00 AM",
    scheduled_end="10/25/2025 5:00 PM",
    estimated_effort=16,
    current_status="On track",
    description="Create login page with OAuth",
    assigned_to="user@company.com",
    story_points=5
)

print(f"Story created: {story['url']}")
```

---

### 5. fetch_ado_data.py - Data Fetcher

**Purpose:** Fetch work items from Azure DevOps and export to CSV

**What It Fetches:**
1. **Work Item Hierarchy** (Epic → Feature → Story)
2. **All User Stories** with full details
3. **All Tasks** with time tracking data

**Output Files:**
- `work_item_hierarchy_YYYYMMDD_HHMMSS.csv`
- `all_user_stories_raw_data_YYYYMMDD_HHMMSS.csv`
- `all_tasks_raw_data_YYYYMMDD_HHMMSS.csv`

**Configuration:**
Update these variables in the script:
```python
ORGANIZATION = "your-org"
PROJECT = "your-project"
PAT = "your-pat-token"
AREA_PATH_FILTER = "Product Team\\Product Team - 2025"
```

**Run:**
```bash
python fetch_ado_data.py
```

---

## 💬 Using the Query Assistant

### Quick Query Buttons

Use the sidebar buttons for common queries:
- **Tasks with overruns**
- **Tasks for Ashish**
- **All stories**
- **High risk stories**
- **Sprint velocity**
- **Hierarchy view**

### Natural Language Queries

Type queries in the chat:

**Examples:**
```
Show tasks with overruns
Show tasks for Ashish
Show all stories
Show high risk stories
Show sprint velocity
Show hierarchy
Show tasks in progress
Show new stories
```

### Query Response Format

Each query returns:
1. **Message**: Summary (e.g., "Found 15 tasks for Ashish")
2. **Data Table**: Results displayed in expandable dataframe
3. **SQL Query**: Displayed in expander for debugging

---

## ✍️ Creating Work Items

### Create User Story

1. Navigate to **"✍️ Create Work Items"** page
2. Fill in the form:
   - **Title**: Story title
   - **Description**: Detailed description
   - **Feature**: Parent feature title
   - **Area Path**: Team area path
   - **Iteration**: Sprint/iteration path
   - **Dates**: Scheduled start/end
   - **Effort**: Estimated hours
   - **Status**: On track / At risk / Blocked
   - **Assignee**: Email address
   - **Story Points**: (optional)
   - **Priority**: 1-4 (1=High, 4=Very Low)
3. Click **"Create User Story"**
4. Confirm writeback to Azure DevOps
5. View created story details and URL

### Create Task

1. Select **"Task"** tab
2. Fill in the form:
   - **Title**: Task title
   - **Description**: Task details
   - **Parent Story ID**: User story ID
   - **Area Path / Iteration**: Same as above
   - **Remaining Work**: Hours
   - **Activity**: Development / Testing / etc.
   - **Assignee**: Email address
3. Click **"Create Task"**
4. Confirm and view created task

---

## 🔄 Data Synchronization

### Manual Sync from CSV

1. Click **"🔄 Sync Data from CSV"** in sidebar
2. Loads latest CSVs from `data/` folder into DuckDB
3. Updates statistics

### Fetch Live Data from Azure DevOps

1. Check **"🚀 Fetch Live data"** checkbox
2. Click **"▶️ Run Pipeline"**
3. Waits for `fetch_ado_data.py` to complete
4. Auto-syncs new data to DuckDB
5. Refreshes statistics

**Note:** This requires Azure DevOps PAT with "Work Items (Read)" permissions.

---

## 🧠 LLM Integration (Future Enhancement)

The POC uses **pattern-based query matching**. For production, integrate **Azure OpenAI** for natural language understanding.

### Reference: NLUEngine (from new_scrum/components)

The `nlu_engine.py` component demonstrates LLM integration using **Azure OpenAI**:

**Key Capabilities:**
1. **Intent Classification**
   - `add_update` - User providing status update
   - `get_update` - User querying updates
   - `list_projects` - User asking about projects

2. **Entity Extraction**
   - Project name
   - User story
   - Task description
   - Status (To Do / In Progress / Completed)
   - Dates (start, end, update date)

3. **Query Parameter Extraction**
   - User name/email
   - Project filter
   - Status filter
   - Date range

4. **Story Creation Parameter Extraction**
   - Parse natural language requests into structured story fields
   - Handle relative dates ("next Monday", "tomorrow")
   - Convert durations ("3 days" → 24 hours)

**Example Integration:**

```python
from langchain_openai import AzureChatOpenAI
# from langchain.prompts import ChatPromptTemplate
from langchain_core.prompts import PromptTemplate

class NLUEngine:
    def __init__(self, azure_endpoint, api_key, api_version, model_name="gpt-4"):
        self.llm = AzureChatOpenAI(
            azure_endpoint=azure_endpoint,
            api_key=api_key,
            api_version=api_version,
            model_name=model_name,
            temperature=0
        )

    def parse_update(self, user_input, user_email):
        """Parse natural language into structured data"""
        prompt = ChatPromptTemplate.from_messages([
            ("system", "Extract project, task, status, dates from user input..."),
            ("user", "{input}")
        ])

        chain = prompt | self.llm
        response = chain.invoke({"input": user_input})

        return json.loads(response.content)
```

**LLM Call Location:**

The LLM is invoked in:
- `backend/services/nlu_engine.py:100` - `parse_update()`
- `backend/services/nlu_engine.py:187` - `classify_intent()`
- `backend/services/nlu_engine.py:239` - `extract_query_params()`
- `backend/services/nlu_engine.py:343` - `generate_updates_summary()`
- `backend/services/nlu_engine.py:425` - `extract_story_creation_params()`

**To Add LLM to POC:**

1. Install dependencies:
   ```bash
   pip install langchain langchain-openai
   ```

2. Replace `QueryAgent` pattern matching with NLU:
   ```python
   from agents.nlu_agent import NLUAgent  # New agent

   nlu = NLUAgent(
       azure_endpoint=st.secrets["AZURE_OPENAI_ENDPOINT"],
       api_key=st.secrets["AZURE_OPENAI_KEY"],
       api_version="2023-05-15"
   )

   result = nlu.classify_and_execute(user_input)
   ```

3. Configure `.streamlit/secrets.toml`:
   ```toml
   AZURE_OPENAI_ENDPOINT = "https://your-resource.openai.azure.com/"
   AZURE_OPENAI_KEY = "your-api-key"
   ```

---

## 🔐 Security

### Azure DevOps PAT

**Required Permissions:**
- **Work Items (Read, Write, & Manage)** - For creating and querying work items

**Best Practices:**
- Store PAT in environment variables, not in code
- Use minimum required permissions
- Rotate PAT tokens regularly (e.g., every 90 days)
- Never commit PAT to version control

### Environment Variables

```bash
# .env file (DO NOT COMMIT)
AZURE_DEVOPS_ORG=your-org
AZURE_DEVOPS_PROJECT=your-project
AZURE_DEVOPS_PAT=your-pat-token

# Optional for LLM integration
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_KEY=your-api-key
```

---

## 🐛 Troubleshooting

### Issue: No data showing in Query Assistant

**Solution:**
1. Run `python fetch_ado_data.py` first
2. Check if `data/` folder has CSV files
3. Click "🔄 Sync Data from CSV" in sidebar
4. Check statistics in sidebar (should show counts > 0)

### Issue: "Azure DevOps connection failed"

**Solution:**
1. Verify PAT is valid and not expired
2. Check PAT has "Work Items (Read, Write, & Manage)" permissions
3. Verify organization and project names are correct
4. Test connection: `curl -u :YOUR_PAT https://dev.azure.com/YOUR_ORG/_apis/projects?api-version=7.0`

### Issue: Query returns no results

**Solution:**
1. Check if data exists in DuckDB: View statistics in sidebar
2. Try different query patterns (see help message)
3. Use quick query buttons to test
4. View SQL in expander to debug query logic

### Issue: Cannot create work items

**Solution:**
1. Verify ADO is enabled (check sidebar for "ADO Writeback: Enabled")
2. Ensure parent feature/story exists
3. Check area path and iteration path are valid
4. Verify assigned-to email matches ADO user

### Issue: DuckDB locked error

**Solution:**
1. Close all other instances of the app
2. Delete `data/scrum.duckdb` (will be recreated)
3. Run sync again

---

## 📊 Performance

- **DuckDB** provides in-memory SQL performance
- **Indexes** on frequently queried columns (assignee, story_id)
- **CSV snapshots** reduce API calls to Azure DevOps
- **Pattern matching** is instant (no LLM latency)

**Typical Query Times:**
- Simple queries (<1000 rows): <50ms
- Complex joins (hierarchy): <200ms
- Full table scans: <500ms

---

## 🚀 Future Enhancements

### Short-term (POC → MVP)
- [x] ✅ Add Azure OpenAI NLU for natural language understanding
- [x] ✅ Implement intent classification (query vs create vs update)
- [x] ✅ Add entity extraction for user names, projects, dates
- [x] ✅ Add charts (Plotly): velocity trends, burndown, overruns
- [ ] Auto-sync every 5 minutes
- [ ] Conversation memory (chat history persistence)

### Medium-term (MVP → Production)
- [ ] Multi-user authentication (see `auth.py` reference)
- [ ] Google Sheets integration for Scrum updates
- [ ] Story creation via natural language ("Create a story for login page, 5 points, due next Monday")
- [ ] Bulk operations (create multiple tasks at once)
- [ ] Email notifications for created work items
- [ ] Export query results to Excel/CSV

### Long-term (Production Features)
- [ ] Multi-project support
- [ ] Advanced analytics (predictive velocity, risk detection)
- [ ] Slack/Teams integration
- [ ] Voice input support
- [ ] Mobile-responsive UI
- [ ] Admin dashboard for usage analytics

---

## 📚 Related Documentation

- [Azure DevOps REST API](https://learn.microsoft.com/en-us/rest/api/azure/devops/)
- [DuckDB Documentation](https://duckdb.org/docs/)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [LangChain Azure OpenAI](https://python.langchain.com/docs/integrations/llms/azure_openai)

---

## 🤝 Contributing

### Adding a New Query Pattern

1. Open `agents/query_agent.py`
2. Add pattern detection in `process_query()`:
   ```python
   if 'blocked' in query_lower:
       return self._query_blocked_items()
   ```
3. Implement query method:
   ```python
   def _query_blocked_items(self):
       sql = "SELECT * FROM stories WHERE state = 'Blocked'"
       results = self.db.query(sql)
       return {"message": f"Found {len(results)} blocked items",
               "data": results, "sql": sql}
   ```

### Adding a New Quick Query Button

1. Open `app.py`
2. Add button in sidebar:
   ```python
   if st.sidebar.button("🚫 Blocked Items"):
       st.session_state.messages.append({
           "role": "user",
           "content": "Show blocked items"
       })
       st.rerun()
   ```

---

## 📝 License

Internal POC - Not for production use without proper security review.

---

## 📧 Support

For issues or questions:
1. Check **Troubleshooting** section
2. Review **Architecture** to understand data flow
3. Inspect SQL queries in UI expanders
4. Check console logs for detailed error messages

---

**Version:** 1.0.0
**Last Updated:** October 2025
**Maintainer:** Product Team
