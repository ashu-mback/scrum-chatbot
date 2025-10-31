# Scrum Assistant POC - Architecture Documentation

## 📋 Table of Contents
- [System Overview](#system-overview)
- [Architecture Diagram](#architecture-diagram)
- [Technology Stack](#technology-stack)
- [Directory Structure](#directory-structure)
- [Core Components](#core-components)
- [Data Flow](#data-flow)
- [Key Features](#key-features)
- [Architecture Decisions](#architecture-decisions)

---

## 🎯 System Overview

The **Scrum Assistant POC** is a natural language query interface for Azure DevOps data, built with Streamlit. It allows users to query sprint data, tasks, stories, and hierarchies using conversational language, powered by OpenAI's LLM for natural language understanding.

**Key Capabilities:**
- 🔍 Natural language query processing
- 📊 Real-time data visualization and analytics
- ✍️ Azure DevOps work item creation
- 🔄 Live data synchronization from Azure DevOps
- 🧠 5-step transparent thinking process display
- 📈 Interactive charts and dashboards

---

## 🏗️ Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         Streamlit UI Layer                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │  Query Page  │  │Create Page   │  │  Analytics Page      │  │
│  │  (Chat UI)   │  │ (Work Items) │  │  (Charts/Metrics)    │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
└────────────┬─────────────────┬───────────────────┬──────────────┘
             │                 │                   │
┌────────────▼─────────────────▼───────────────────▼──────────────┐
│                      Agent Layer (Core Logic)                    │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────────────┐   │
│  │ QueryAgent  │  │ NLU Engine   │  │ Thinking Steps Mgr   │   │
│  │             │  │ (OpenAI LLM) │  │                      │   │
│  └──────┬──────┘  └───────┬──────┘  └──────────────────────┘   │
│         │                 │                                      │
│  ┌──────▼─────────────────▼─────────┐  ┌──────────────────┐   │
│  │     Query Wrappers              │  │  Chart Generator │   │
│  │  (Dynamic Query Building)        │  │                  │   │
│  └──────────────────────────────────┘  └──────────────────┘   │
└────────────┬────────────────────────────────────┬──────────────┘
             │                                    │
┌────────────▼────────────────────────────────────▼──────────────┐
│                       Data Layer                                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐ │
│  │ DataSyncAgent│  │ DuckDB       │  │  CSV Files           │ │
│  │              │  │ (In-memory)  │  │  (tasks/stories/     │ │
│  │              │  │              │  │   hierarchy)         │ │
│  └──────┬───────┘  └──────────────┘  └──────────────────────┘ │
└─────────┼──────────────────────────────────────────────────────┘
          │
┌─────────▼─────────────────────────────────────────────────────┐
│                    External Integration                        │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │           Azure DevOps REST API                          │ │
│  │  (fetch_ado_data.py - Data Pipeline)                     │ │
│  └──────────────────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────────────┘
```

---

## 🛠️ Technology Stack

### **Frontend**
- **Streamlit** 1.29+ - Web UI framework
- **Plotly** 5.18+ - Interactive charts and visualizations

### **Data Processing**
- **DuckDB** 0.9+ - In-memory analytical database
- **Pandas** 2.0+ - Data manipulation and analysis

### **AI/NLU**
- **LangChain** 1.0.2 - LLM orchestration framework
- **OpenAI API** 2.6.1 - GPT models for natural language understanding
- **Tiktoken** 0.8+ - Token counting for LLM context management

### **Data Integration**
- **Requests** 2.31+ - HTTP client for Azure DevOps API
- **Python-dotenv** 1.0+ - Environment variable management

### **Others**
- **TQDM** 4.66+ - Progress bars
- **Pydantic** 2.0+ - Data validation

---

## 📁 Directory Structure

```
poc/
├── app.py                      # Main Streamlit application entry point
├── app_new.py                  # Alternative app version
├── requirements.txt            # Python dependencies
├── fetch_ado_data.py          # Azure DevOps data fetching pipeline
├── generate_metadata.py        # Metadata generation for CSV files
├── create_workitems.py        # ADO work item creation logic
│
├── agents/                     # Core business logic agents
│   ├── __init__.py
│   ├── query_agent.py         # Query routing and processing
│   ├── nlu_engine.py          # Natural language understanding
│   ├── data_sync.py           # CSV to DuckDB synchronization
│   ├── thinking_steps.py      # 5-step thinking process manager
│   ├── query_wrappers.py      # Dynamic SQL query builders
│   ├── analysis_template.py   # Query analysis templates
│   ├── column_selector.py     # Column selection for queries
│   ├── stored_procedures.py   # Pre-built query procedures
│   └── charts.py              # Chart generation utilities
│
├── pages/                      # Streamlit multi-page components
│   ├── __init__.py
│   ├── query_page.py          # Query assistant chat interface
│   ├── create_page.py         # Work item creation form
│   └── analytics_page.py      # Analytics dashboard
│
├── data/                       # Data storage
│   ├── tasks.csv              # Azure DevOps tasks export
│   ├── stories.csv            # User stories export
│   ├── hierarchy.csv          # Epic/Feature/Story hierarchy
│   └── scrum.duckdb           # DuckDB database file
│
├── metadata/                   # Column metadata for filtering
│   ├── tasks_metadata.json
│   ├── stories_metadata.json
│   └── hierarchy_metadata.json
│
├── .streamlit/                 # Streamlit configuration
│   ├── config.toml
│   └── secrets.toml.example   # API keys template
│
├── extras/                     # Utility scripts
│   ├── diagnose_imports.py
│   ├── test_versions.py
│   └── fetch_ado_data.py
│
└── readme/                     # Documentation assets
```

---

## 🧩 Core Components

### 1. **Query Agent** (`agents/query_agent.py`)
**Purpose:** Main query orchestrator that routes natural language queries to appropriate handlers.

**Responsibilities:**
- Receives user queries from UI
- Coordinates with NLU Engine for parameter extraction
- Routes to specialized query methods (tasks, stories, hierarchy)
- Manages 5-step thinking process visualization
- Returns structured results with SQL and metadata

**Key Methods:**
- `process_query()` - Main query processing pipeline
- `_query_tasks_by_assignee()` - Task filtering by person
- `_query_tasks_with_overruns()` - Time tracking analysis
- `_query_sprint_velocity()` - Sprint metrics calculation
- `_query_high_risk_stories()` - Risk analysis

---

### 2. **NLU Engine** (`agents/nlu_engine.py`)
**Purpose:** Natural language understanding powered by OpenAI GPT models.

**Responsibilities:**
- Extract query parameters (assignee, work item type, status, filters)
- Intent classification
- Entity recognition from natural language
- Context-aware parameter extraction

**Key Features:**
- Uses OpenAI GPT-3.5/GPT-4 via LangChain
- Few-shot learning with examples
- Structured output parsing
- Fallback to pattern matching if LLM unavailable

---

### 3. **Data Sync Agent** (`agents/data_sync.py`)
**Purpose:** Manages data synchronization between CSV files and DuckDB.

**Responsibilities:**
- Load CSV files into DuckDB tables
- Maintain in-memory database connection
- Provide query execution interface
- Track sync timestamps and statistics

**Schema:**
```sql
-- Tasks table
CREATE TABLE tasks (
    task_id, task_title, state, assigned_to,
    sprint, original_estimate, completed_work, remaining_work,
    user_story_title, created_date, ...
)

-- Stories table
CREATE TABLE stories (
    id, title, state, assigned_to, sprint,
    story_points, priority, risk, tags, ...
)

-- Hierarchy table
CREATE TABLE hierarchy (
    epic_id, epic_title, feature_id, feature_title,
    story_id, story_title, story_state, story_assigned_to, ...
)
```

---

### 4. **Thinking Steps Manager** (`agents/thinking_steps.py`)
**Purpose:** Manages transparent 5-step thinking process display.

**5 Steps:**
1. **Classify Intent** - Determine query type
2. **Extract Parameters** - Parse filters from natural language
3. **Route Query** - Select appropriate query method
4. **Apply Filters** - Show applied filters
5. **Execute & Return** - Display results summary

**Features:**
- Real-time step updates
- Success/error status indicators
- User-friendly descriptions
- No SQL exposure (shows filters instead)

---

### 5. **Query Wrappers** (`agents/query_wrappers.py`)
**Purpose:** Dynamic SQL query generation with filter management.

**Capabilities:**
- Generic query builder for any table
- Dynamic filter application
- Column selection based on metadata
- Parameterized query construction
- SQL injection prevention

---

### 6. **Chart Generator** (`agents/charts.py`)
**Purpose:** Create interactive Plotly visualizations.

**Chart Types:**
- Sprint velocity trends
- Burndown charts
- Task distribution by assignee
- Story point completion rates
- Risk heat maps
- Time tracking analysis

---

### 7. **ADO Work Item Creator** (`create_workitems.py`)
**Purpose:** Create work items in Azure DevOps via REST API.

**Features:**
- Create tasks, stories, features, epics
- Set hierarchy relationships (parent-child)
- Configure fields (assignee, priority, story points)
- Validation before creation
- Error handling and rollback

---

## 🔄 Data Flow

### Query Processing Flow

```
User Input (Natural Language)
    ↓
Query Page (Streamlit UI)
    ↓
Query Agent.process_query()
    ↓
Step 1: Classify Intent
    ↓
Step 2: NLU Engine.extract_query_params()
    ├─→ OpenAI API (GPT model)
    └─→ Returns: { assignee, work_item_type, status, filters }
    ↓
Step 3: Route to appropriate query method
    ↓
Step 4: Build SQL with filters
    ├─→ Query Wrappers (dynamic queries)
    └─→ Direct SQL (legacy queries)
    ↓
Step 5: Execute query on DuckDB
    ↓
Data Sync Agent.query()
    ↓
DuckDB (in-memory database)
    ↓
Return Results (DataFrame + metadata)
    ↓
Display in Streamlit UI
```

### Data Synchronization Flow

```
Azure DevOps REST API
    ↓
fetch_ado_data.py (Pipeline)
    ↓
Export to CSV files (tasks.csv, stories.csv, hierarchy.csv)
    ↓
Data Sync Agent.sync_from_csv()
    ↓
Load into DuckDB tables
    ↓
Ready for querying
```

---

## ✨ Key Features

### 1. **Natural Language Queries**
Users can ask questions like:
- "Show tasks for Ashish"
- "What tasks have time overruns?"
- "Show sprint velocity"
- "Find high risk stories"

### 2. **Transparent Thinking Process**
5-step visualization shows:
- What the system understood
- Which filters were applied
- How the query was routed
- Execution results

### 3. **Dynamic Query System**
- Automatic filter extraction from natural language
- Dynamic SQL generation
- No hardcoded queries needed
- Extensible to new query patterns

### 4. **Metadata-Driven Filtering**
JSON metadata files define:
- Which columns are filterable
- Top 5 unique values per column
- Column types and constraints
- Enables smart filter suggestions

### 5. **Live Data Integration**
- Fetch latest data from Azure DevOps
- Automatic CSV export
- Background sync to database
- Real-time statistics

### 6. **Interactive Analytics**
- Sprint velocity charts
- Task distribution graphs
- Time tracking visualizations
- Risk analysis dashboards

---

## 🎨 Architecture Decisions

### **Why DuckDB?**
- ✅ Fast in-memory analytical queries
- ✅ No server setup required
- ✅ SQL interface with Pandas integration
- ✅ Perfect for POC/small datasets
- ✅ Embeddable (single file database)

### **Why Streamlit?**
- ✅ Rapid prototyping
- ✅ Built-in chat interface
- ✅ Easy deployment
- ✅ Python-native (no separate frontend)
- ✅ Great for data apps

### **Why OpenAI LLM for NLU?**
- ✅ Superior natural language understanding
- ✅ No training data required
- ✅ Handles variations and typos well
- ✅ Easy to extend with new query types
- ✅ Context-aware parsing

### **Why CSV as intermediate storage?**
- ✅ Human-readable
- ✅ Easy to inspect and debug
- ✅ Version control friendly
- ✅ Can be edited manually if needed
- ✅ Universal format support

### **Why separate thinking steps?**
- ✅ Transparency for users
- ✅ Debugging and troubleshooting
- ✅ User trust and confidence
- ✅ Educational value
- ✅ Better error messages

---

## 🔐 Security Considerations

1. **API Keys:** Stored in `.streamlit/secrets.toml` (not in version control)
2. **SQL Injection:** Parameterized queries via DuckDB
3. **Input Validation:** Pydantic models for data validation
4. **Rate Limiting:** OpenAI API rate limits respected
5. **Access Control:** Azure DevOps PAT token with minimal permissions

---

## 🚀 Deployment Considerations

### **Local Development**
```bash
pip install -r requirements.txt
streamlit run app.py
```

### **Production Deployment**
- **Streamlit Cloud:** Direct GitHub integration
- **Docker:** Containerize with `Dockerfile`
- **Cloud Run / Azure App Service:** Serverless deployment
- **Environment Variables:** Use secrets management

---

## 📈 Future Enhancements

1. **Advanced Analytics**
   - Predictive sprint planning
   - Team velocity forecasting
   - Anomaly detection

2. **Enhanced NLU**
   - Multi-turn conversations
   - Context retention across queries
   - Query suggestions

3. **Real-time Updates**
   - WebSocket connection to Azure DevOps
   - Live dashboard updates
   - Push notifications

4. **Collaboration Features**
   - Shared queries and dashboards
   - Team annotations
   - Export reports

5. **Performance Optimization**
   - Query result caching
   - Incremental data sync
   - Background processing

---

## 📝 Version History

- **v1.0** - Initial POC with NLU-based queries
- **v1.1** - Added thinking steps visualization
- **v1.2** - Dynamic query system with filter extraction
- **v1.3** - Metadata-driven filtering (current)

---

## 👥 Contributors

Built for Scrum Master productivity and Azure DevOps data insights.

---

**Last Updated:** October 30, 2025
