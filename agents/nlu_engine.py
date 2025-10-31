"""
NLU Engine for POC
Adapted from new_scrum/components/nlu_engine.py
Uses Azure OpenAI for natural language understanding
"""

from langchain_openai import AzureChatOpenAI
from langchain_core.prompts import ChatPromptTemplate  # Updated for LangChain v1.0+
from typing import Dict, Optional
import json
import os

# Try to import Streamlit for secrets (optional)
try:
    import streamlit as st
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False


class NLUEngine:
    """Natural Language Understanding engine using Azure OpenAI."""

    def __init__(
        self,
        azure_endpoint: Optional[str] = None,
        api_key: Optional[str] = None,
        api_version: str = "2023-05-15",
        model_name: str = "gpt-4"
    ):
        """
        Initialize NLU engine with Azure OpenAI.

        Args:
            azure_endpoint: Azure OpenAI endpoint URL
            api_key: Azure OpenAI API key
            api_version: API version
            model_name: Model to use (default: gpt-4)

        Configuration priority:
            1. Explicit parameters
            2. Streamlit secrets (if available)
            3. Environment variables
        """
        # Try Streamlit secrets first, then env vars
        if not azure_endpoint and HAS_STREAMLIT and hasattr(st, 'secrets'):
            try:
                azure_endpoint = st.secrets["azure"]["endpoint"]
            except:
                pass

        if not api_key and HAS_STREAMLIT and hasattr(st, 'secrets'):
            try:
                api_key = st.secrets["azure"]["api_key"]
            except:
                pass

        if not model_name and HAS_STREAMLIT and hasattr(st, 'secrets'):
            try:
                model_name = st.secrets["azure"].get("model_name", "gpt-4")
            except:
                pass

        # Fall back to environment variables
        azure_endpoint = azure_endpoint or os.getenv("AZURE_OPENAI_ENDPOINT")
        api_key = api_key or os.getenv("AZURE_OPENAI_KEY")
        api_version = os.getenv("AZURE_OPENAI_API_VERSION", api_version)

        if not azure_endpoint or not api_key:
            raise ValueError(
                "Azure OpenAI credentials not provided. "
                "Set AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_KEY environment variables."
            )

        try:
            self.llm = AzureChatOpenAI(
                azure_endpoint=azure_endpoint,
                api_key=api_key,
                api_version=api_version,
                model_name=model_name,
                temperature=0
            )
            self.enabled = True
        except Exception as e:
            print(f"Failed to initialize Azure OpenAI: {str(e)}")
            self.enabled = False
            raise

    def classify_intent(self, user_input: str) -> str:
        """
        Classify user intent as query, create, update, or analytics.

        Args:
            user_input: User's natural language input

        Returns:
            Intent classification: 'query', 'create', 'update', 'analytics', or 'unknown'
        """
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", """You are an AI assistant that classifies user intents for a Scrum assistant.

Classify the user's message into ONE of these intents:
- query: User is asking to see or query work items (tasks, stories, hierarchy, etc.)
- create: User wants to create new work items (stories, tasks, etc.)
- update: User wants to update existing work items
- analytics: User wants to see charts, trends, velocity, burndown, or analytics
- unknown: Cannot determine intent

Examples:
- "Show tasks with overruns" → query
- "Show me tasks for Ashish" → query
- "Create a new user story for login page" → create
- "Update task 123 status to completed" → update
- "Show me velocity trends" → analytics
- "Display burndown chart" → analytics
- "Show sprint velocity chart" → analytics
- "Hello" → unknown

Respond with ONLY the intent name: query, create, update, analytics, or unknown"""),
            ("user", "{input}")
        ])

        try:
            chain = prompt_template | self.llm
            response = chain.invoke({"input": user_input})

            intent = response.content.strip().lower()

            if intent not in ['query', 'create', 'update', 'analytics', 'unknown']:
                return 'unknown'

            return intent

        except Exception as e:
            print(f"Error classifying intent: {str(e)}")
            return 'unknown'

    def extract_query_params(self, user_input: str) -> Dict:
        """
        Extract query parameters from user input.

        Args:
            user_input: User's natural language query

        Returns:
            Dictionary with query parameters (assignee, project, status, type)
        """
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", """You are an AI assistant that extracts query parameters from user requests.

Extract the following information:
- assignee: ANY name or partial name mentioned (e.g., "ashish", "Riya", "john", "santosh", "shruti", "karthik", "vinay", etc.)
- project: Project name if mentioned
- status: Status filter if mentioned ("New", "Active", "Resolved", "Closed", "To Do", "In Progress", "Completed")
- work_item_type: Type of work item ("task", "story", "epic", "feature", "hierarchy")
- time_filter: Time-related filter ("overrun", "behind schedule", "at risk")
- sprint: Sprint name if mentioned

Examples:
- "Show tasks with overruns" → {{"assignee": null, "work_item_type": "task", "time_filter": "overrun"}}
- "Show tasks for Ashish" → {{"assignee": "ashish", "work_item_type": "task"}}
- "Show all stories" → {{"work_item_type": "story"}}
- "Show high risk stories" → {{"work_item_type": "story", "status": "high risk"}}
- "Show tasks in progress" → {{"work_item_type": "task", "status": "Active"}}
- "Show sprint velocity" → {{"work_item_type": "story", "time_filter": "velocity"}}

Respond ONLY with a valid JSON object:
{{
    "assignee": "name or null",
    "project": "project name or null",
    "status": "status or null",
    "work_item_type": "task/story/epic/feature/hierarchy or null",
    "time_filter": "overrun/velocity/at_risk or null",
    "sprint": "sprint name or null"
}}"""),
            ("user", "{input}")
        ])

        try:
            chain = prompt_template | self.llm
            response = chain.invoke({"input": user_input})

            content = response.content.strip()

            # Remove markdown code blocks if present
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]

            content = content.strip()

            # Parse JSON
            params = json.loads(content)

            # Convert null strings to None
            for key in params:
                if params[key] in ["null", "None"]:
                    params[key] = None

            return params

        except Exception as e:
            print(f"Error extracting query parameters: {str(e)}")
            return {
                "assignee": None,
                "project": None,
                "status": None,
                "work_item_type": None,
                "time_filter": None,
                "sprint": None
            }

    def extract_story_creation_params(self, user_input: str) -> Optional[Dict]:
        """
        Extract parameters for creating a user story from natural language.

        Args:
            user_input: User's natural language request

        Returns:
            Dictionary with story creation parameters or None if extraction fails
        """
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", """You are an AI assistant that extracts parameters for creating Azure DevOps user stories.

Extract the following information from the user's request:
- story_title: Title of the user story (REQUIRED)
- description: Detailed description of what needs to be done (REQUIRED)
- feature_title: Parent feature title (optional)
- area_path: Area path (optional)
- iteration_path: Iteration/sprint path (optional)
- scheduled_start: Start date in MM/DD/YYYY format (optional)
- scheduled_end: End date in MM/DD/YYYY format (optional)
- estimated_effort: Estimated hours (optional)
- current_status: Must be one of "On track", "At risk", or "Blocked" (default: "On track")
- assigned_to: Email address (optional)
- story_points: Story points as a number (optional)
- priority: Priority 1-4 (1=High, 2=Medium, 3=Low, 4=Very Low) (default: 2)

Date handling:
- Convert relative dates like "next Monday", "tomorrow" to MM/DD/YYYY format
- If only duration is mentioned (e.g., "3 days"), calculate dates from today

Effort handling:
- Convert phrases like "3 days" to hours (3 days = 24 hours)
- Convert "1 week" to 40 hours (5 working days × 8 hours)

If REQUIRED fields are missing, set them to null.

Respond ONLY with a valid JSON object:
{{
    "story_title": "Story title or null",
    "description": "Detailed description or null",
    "feature_title": "feature name or null",
    "area_path": "area path or null",
    "iteration_path": "iteration path or null",
    "scheduled_start": "MM/DD/YYYY or null",
    "scheduled_end": "MM/DD/YYYY or null",
    "estimated_effort": number or null,
    "current_status": "On track",
    "assigned_to": "email@company.com or null",
    "story_points": number or null,
    "priority": 2
}}"""),
            ("user", "{input}")
        ])

        try:
            chain = prompt_template | self.llm
            response = chain.invoke({"input": user_input})

            content = response.content.strip()

            # Remove markdown code blocks if present
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]

            content = content.strip()

            # Parse JSON
            params = json.loads(content)

            # Convert null strings to None
            for key in params:
                if isinstance(params[key], str) and params[key].lower() in ["null", "none"]:
                    params[key] = None

            return params

        except json.JSONDecodeError as e:
            print(f"Failed to parse story creation parameters: {str(e)}")
            return None
        except Exception as e:
            print(f"Error extracting story creation parameters: {str(e)}")
            return None


# Test function
if __name__ == "__main__":
    try:
        nlu = NLUEngine()

        # Test intent classification
        test_queries = [
            "Show tasks with overruns",
            "Create a new user story for login page",
            "Show me velocity trends",
            "Update task status"
        ]

        print("Testing Intent Classification:")
        for query in test_queries:
            intent = nlu.classify_intent(query)
            print(f"  '{query}' → {intent}")

        # Test query parameter extraction
        print("\nTesting Query Parameter Extraction:")
        test_query = "Show tasks for Ashish"
        params = nlu.extract_query_params(test_query)
        print(f"  '{test_query}' → {params}")

    except ValueError as e:
        print(f"NLU Engine not configured: {e}")
        print("Set AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_KEY environment variables to test.")
