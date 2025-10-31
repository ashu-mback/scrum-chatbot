# Analysis Template - LLM-Based Query Analyzer

## Overview

`analysis_template.py` is an intelligent query analyzer that uses Azure OpenAI to extract structured filter parameters from natural language queries. It acts as the "brain" of the dynamic query system, translating human-readable questions into database-specific filter dictionaries.

---

## Table of Contents

- [Architecture](#architecture)
- [Key Features](#key-features)
- [Supported Tables & Filters](#supported-tables--filters)
- [Configuration](#configuration)
- [Usage Examples](#usage-examples)
- [How It Works](#how-it-works)
- [API Reference](#api-reference)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    User Natural Language                     │
│         "Show active tasks for Ashish with overruns"         │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    QueryAnalyzer (LLM)                       │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Prompt Engineering:                                 │   │
│  │  - Table schemas with filterable columns            │   │
│  │  - Synonym handling (in progress → Active)          │   │
│  │  - Query examples & patterns                        │   │
│  └─────────────────────────────────────────────────────┘   │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                  Structured Output (JSON)                    │
│  {                                                           │
│    "table": "tasks",                                         │
│    "filters": {                                              │
│      "assigned_to": "Ashish",                                │
│      "state": "Active",                                      │
│      "has_overrun": true                                     │
│    }                                                          │
│  }                                                            │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
                  QueryWrappers → SQL Execution
```

---

## Key Features

### 🧠 **Intelligent Extraction**
- Understands natural language variations
- Handles synonyms automatically (e.g., "in progress" = "Active")
- Context-aware table detection
- Multi-filter support with complex combinations

### 🔍 **Comprehensive Coverage**
- **Hierarchy Table**: 8 filterable columns
- **Stories Table**: 12 filterable columns
- **Tasks Table**: 13 filterable columns
- **Total Combinations**: 767 practical queries

### 🛡️ **Robust & Safe**
- Returns None for unextracted filters (not guessing)
- JSON schema validation
- Error handling with graceful fallback
- Extraction metadata for debugging

### 🚀 **Performance**
- Zero-shot LLM extraction
- No training required
- Works with any Azure OpenAI model (GPT-4 recommended)

---

## Supported Tables & Filters

### 1. **HIERARCHY Table** (8 filters)

| Filter | Type | Example Values |
|--------|------|----------------|
| `epic_title` | text | "Chatbot", "Finance" |
| `epic_state` | text | "New", "Active", "Closed" |
| `feature_title` | text | "Feature - Automated" |
| `feature_state` | text | "New", "Active", "Closed" |
| `story_title` | text | "Implement chatbot NLP" |
| `story_state` | text | "New", "Active", "Closed" |
| `story_assigned_to` | text | "Ashish", "Shruti", "Santosh" |
| `story_url` | text | "https://dev.azure.com/..." |

**Example Queries:**
- "Show hierarchy for Chatbot epic"
- "Show active features in Finance epic"
- "Show stories assigned to Ashish"

---

### 2. **STORIES Table** (12 filters)

| Filter | Type | Example Values |
|--------|------|----------------|
| `title` | text | "Implement login page" |
| `state` | text | "New", "Active", "Closed" |
| `assigned_to` | text | "Ashish", "Shruti" |
| `sprint` | text | "Sprint 2025_5" |
| `story_points` | float | 5.0, 8.0 |
| `story_points_min` | float | 3.0 (for ranges) |
| `story_points_max` | float | 8.0 (for ranges) |
| `priority` | text | "1", "2" |
| `original_estimate` | float | 40.0 (hours) |
| `remaining_work` | float | 20.0 (hours) |
| `completed_work` | float | 20.0 (hours) |
| `tags` | text | "AI", "Backend" |
| `risk` | text | "High", "Medium", "Low" |
| `value_area` | text | "Business", "Technical" |

**Example Queries:**
- "Show stories with high risk"
- "Show active stories for Ashish in Sprint 2025_5"
- "Show stories with 3 to 5 points"
- "Show closed stories with Backend tag"

---

### 3. **TASKS Table** (13 filters)

| Filter | Type | Example Values |
|--------|------|----------------|
| `epic_title` | text | "Chatbot", "Finance" |
| `feature_title` | text | "Feature - Automated" |
| `user_story_title` | text | "Implement chatbot NLP" |
| `task_title` | text | "Setup NLP pipeline" |
| `state` | text | "New", "Active", "Closed" |
| `assigned_to` | text | "Ashish", "Santosh" |
| `sprint` | text | "Sprint 2025_5" |
| `original_estimate` | float | 8.0 (hours) |
| `remaining_work` | float | 4.0 (hours) |
| `completed_work` | float | 6.0 (hours) |
| `priority` | text | "2" |
| `activity` | text | "Development" |
| `tags` | text | "Backend", "API" |
| `has_overrun` | bool | true/false |

**Example Queries:**
- "Show tasks with overruns"
- "Show active tasks for Ashish"
- "Show tasks in Finance feature"
- "Show completed Development tasks"

---

## Configuration

### Prerequisites

```bash
pip install langchain-openai langchain-core
```

### Environment Variables

Set these in your environment or `.streamlit/secrets.toml`:

```bash
export AZURE_OPENAI_ENDPOINT="https://your-resource.openai.azure.com/"
export AZURE_OPENAI_KEY="your-api-key-here"
export AZURE_OPENAI_API_VERSION="2023-05-15"
```

**Or in Streamlit secrets:**

```toml
[azure]
endpoint = "https://your-resource.openai.azure.com/"
api_key = "your-api-key-here"
model_name = "gpt-4"
```

---

## Usage Examples

### Basic Usage

```python
from agents.analysis_template import QueryAnalyzer

# Initialize
analyzer = QueryAnalyzer()

# Extract filters from natural language
result = analyzer.extract_filter_params(
    "Show active tasks for Ashish in Sprint 2025_5 with overruns"
)

print(result)
# Output:
# {
#   "table": "tasks",
#   "filters": {
#     "state": "Active",
#     "assigned_to": "Ashish",
#     "sprint": "Sprint 2025_5",
#     "has_overrun": true
#   },
#   "metadata": {
#     "raw_query": "Show active tasks for Ashish...",
#     "extracted": true
#   }
# }
```

### With Query Execution

```python
from agents.analysis_template import QueryAnalyzer
from agents.query_wrappers import QueryWrappers
from agents.data_sync import DataSyncAgent

# Initialize components
db = DataSyncAgent()
db.sync_from_csv()

analyzer = QueryAnalyzer()
wrappers = QueryWrappers(db.conn)

# Analyze and execute
result = analyzer.analyze_and_execute(
    "Show stories with high risk in Sprint 2025_5",
    wrappers
)

print(f"Message: {result['message']}")
print(f"Rows: {result['row_count']}")
print(result['data'])
```

### Custom Configuration

```python
analyzer = QueryAnalyzer(
    azure_endpoint="https://custom-endpoint.openai.azure.com/",
    api_key="custom-key",
    api_version="2024-02-15",
    model_name="gpt-4-turbo"
)
```

---

## How It Works

### 1. **Prompt Engineering**

The LLM is provided with:
- Complete table schemas with all filterable columns
- Column type information (text, float, bool)
- Value examples for each filter
- Synonym mappings (e.g., "in progress" → "Active")
- Query pattern examples

### 2. **Table Detection Logic**

```python
# Hierarchy keywords
"hierarchy", "epic + feature + story" → hierarchy table

# Stories keywords
"story", "stories", "user story", "risk", "story points" → stories table

# Tasks keywords
"task", "tasks", "overrun" → tasks table

# Default: tasks (if ambiguous)
```

### 3. **Synonym Handling**

| User Input | Normalized Value |
|------------|------------------|
| "in progress", "ongoing" | "Active" |
| "completed", "done", "finished" | "Closed" |
| "new", "to do", "not started" | "New" |
| "behind schedule", "over budget" | has_overrun: true |
| "high risk", "at risk" | risk: "High" |

### 4. **Range Queries**

```
"Show stories with 3 to 5 points"
  ↓
{
  "story_points_min": 3.0,
  "story_points_max": 5.0
}
```

### 5. **Multi-Filter Extraction**

```
"Show active tasks for Ashish in Sprint 2025_5 with Backend tag"
  ↓
{
  "state": "Active",
  "assigned_to": "Ashish",
  "sprint": "Sprint 2025_5",
  "tags": "Backend"
}
```

---

## API Reference

### **Class: QueryAnalyzer**

#### `__init__(azure_endpoint, api_key, api_version, model_name)`

Initialize the QueryAnalyzer with Azure OpenAI credentials.

**Parameters:**
- `azure_endpoint` (str, optional): Azure OpenAI endpoint URL
- `api_key` (str, optional): Azure OpenAI API key
- `api_version` (str): API version (default: "2023-05-15")
- `model_name` (str): Model name (default: "gpt-4")

**Raises:**
- `ValueError`: If credentials not found in environment or Streamlit secrets

---

#### `extract_filter_params(user_input: str) -> Dict`

Extract structured filter parameters from natural language query.

**Parameters:**
- `user_input` (str): User's natural language query

**Returns:**
- `Dict` with keys:
  - `table` (str): Target table name ("hierarchy", "stories", or "tasks")
  - `filters` (Dict): Dictionary of filter_name → value
  - `metadata` (Dict): Extraction metadata

**Example:**
```python
result = analyzer.extract_filter_params(
    "Show active tasks for Ashish"
)

# Returns:
{
    "table": "tasks",
    "filters": {
        "state": "Active",
        "assigned_to": "Ashish"
    },
    "metadata": {
        "raw_query": "Show active tasks for Ashish",
        "extracted": True
    }
}
```

---

#### `analyze_and_execute(user_input: str, query_wrappers) -> Dict`

Complete flow: Extract filters → Execute query → Return results.

**Parameters:**
- `user_input` (str): User's natural language query
- `query_wrappers` (QueryWrappers): QueryWrappers instance with DB connection

**Returns:**
- `Dict` with query results including:
  - `message` (str): Result summary
  - `data` (DataFrame): Query results
  - `sql` (str): Generated SQL
  - `filter_count` (int): Number of filters applied
  - `row_count` (int): Number of rows returned
  - `extraction` (Dict): Extraction metadata

**Example:**
```python
result = analyzer.analyze_and_execute(
    "Show stories with high risk",
    wrappers
)

print(result['message'])  # "Found 5 stories (1 filters applied)"
print(result['data'])     # DataFrame with results
```

---

## Testing

### Run Built-in Tests

```bash
# Test filter extraction
python3 -m agents.analysis_template

# Expected output:
# ============================================================
# QueryAnalyzer Test
# ============================================================
#
# 1. Query: Show active tasks for Ashish in Sprint 2025_5
# ------------------------------------------------------------
# Table: tasks
# Filters: {
#   "state": "Active",
#   "assigned_to": "Ashish",
#   "sprint": "Sprint 2025_5"
# }
# ...
```

### Custom Test Cases

```python
from agents.analysis_template import QueryAnalyzer

analyzer = QueryAnalyzer()

test_cases = [
    "Show tasks with overruns",
    "Show high risk stories",
    "Show hierarchy for Chatbot epic",
    "Show stories with 3 to 5 points for Ashish",
    "Show active tasks in Finance feature"
]

for query in test_cases:
    result = analyzer.extract_filter_params(query)
    print(f"Query: {query}")
    print(f"Table: {result['table']}")
    print(f"Filters: {result['filters']}")
    print()
```

---

## Troubleshooting

### Issue: "Azure OpenAI credentials not provided"

**Solution:**
```bash
# Set environment variables
export AZURE_OPENAI_ENDPOINT="https://your-resource.openai.azure.com/"
export AZURE_OPENAI_KEY="your-api-key"

# Or add to .streamlit/secrets.toml
[azure]
endpoint = "https://your-resource.openai.azure.com/"
api_key = "your-key"
```

---

### Issue: "Failed to initialize Azure OpenAI"

**Possible causes:**
1. Invalid endpoint URL
2. Incorrect API key
3. Network connectivity issues
4. Unsupported API version

**Solution:**
```python
# Test connection
from langchain_openai import AzureChatOpenAI

try:
    llm = AzureChatOpenAI(
        azure_endpoint="your-endpoint",
        api_key="your-key",
        api_version="2023-05-15",
        model_name="gpt-4"
    )
    response = llm.invoke("test")
    print("✓ Connection successful")
except Exception as e:
    print(f"✗ Connection failed: {e}")
```

---

### Issue: "Extraction returns empty filters"

**Possible causes:**
1. Query too ambiguous
2. Unsupported filter keywords
3. LLM misunderstanding query

**Solution:**
```python
# Check extraction metadata
result = analyzer.extract_filter_params("your query")

if not result['filters']:
    print(f"Metadata: {result['metadata']}")

# Try rephrasing query with explicit keywords
"Show tasks" → "Show tasks with state Active"
"Show Ashish's work" → "Show tasks for Ashish"
```

---

### Issue: "Wrong table detected"

**Solution:**
Use explicit table keywords in your query:

```python
# Explicit table references
"Show task overruns" → tasks table
"Show story points" → stories table
"Show epic hierarchy" → hierarchy table

# If still incorrect, check extraction result:
result = analyzer.extract_filter_params(query)
print(f"Detected table: {result['table']}")

# Override if needed:
filters = result['filters']
result = wrappers.query_stories_wrapper(filters)  # Force specific table
```

---

## Performance Considerations

### LLM Latency

Typical extraction time: **1-3 seconds**

**Optimization strategies:**
1. Use faster model (gpt-3.5-turbo) for simple queries
2. Cache common query patterns
3. Batch multiple extractions if possible

```python
# Use faster model for simple queries
analyzer_fast = QueryAnalyzer(model_name="gpt-35-turbo")
```

### Token Usage

- Average tokens per extraction: **~500 tokens**
- Cost per query (GPT-4): **~$0.005**
- Cost per query (GPT-3.5-turbo): **~$0.0005**

---

## Advanced Usage

### Custom Prompt Modification

If you need to customize the extraction logic:

```python
# Subclass QueryAnalyzer
class CustomQueryAnalyzer(QueryAnalyzer):
    def extract_filter_params(self, user_input: str) -> Dict:
        # Add custom preprocessing
        user_input = self.preprocess(user_input)

        # Call parent method
        result = super().extract_filter_params(user_input)

        # Add custom postprocessing
        result = self.postprocess(result)

        return result
```

### Integration with Other NLU Systems

```python
from agents.analysis_template import QueryAnalyzer
from agents.nlu_engine import NLUEngine

# Combine with existing NLU
nlu = NLUEngine()
analyzer = QueryAnalyzer()

# First classify intent
intent = nlu.classify_intent(user_input)

if intent == "query":
    # Use QueryAnalyzer for extraction
    filters = analyzer.extract_filter_params(user_input)
elif intent == "create":
    # Use NLU for story creation
    params = nlu.extract_story_creation_params(user_input)
```

---

## Architecture Decisions

### Why LLM-Based Extraction?

**Pros:**
- ✅ Handles natural language variations
- ✅ No manual pattern maintenance
- ✅ Easy to extend with new filters
- ✅ Context-aware understanding

**Cons:**
- ❌ Requires API access
- ❌ Slight latency (1-3 seconds)
- ❌ Cost per query

**Alternatives considered:**
1. **Rule-based patterns** - Too brittle, high maintenance
2. **Fine-tuned model** - Requires training data, complex deployment
3. **Hybrid approach** - Current best solution with fallback

---

## Related Files

- `stored_procedures.py` - SQL query builders
- `query_wrappers.py` - Query execution wrappers
- `query_agent.py` - Main query agent with integration
- `nlu_engine.py` - Legacy NLU system

---

## License

Part of the Scrum V2 POC project.

---

## Support

For issues or questions:
1. Check [Troubleshooting](#troubleshooting) section
2. Review test cases in `analysis_template.py`
3. Check extraction metadata for debugging

---

**Last Updated**: 2025-01-30
**Version**: 1.0.0
