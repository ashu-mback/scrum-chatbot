#!/usr/bin/env python3
"""
Azure DevOps Work Item Creator
Creates User Stories under Features and Tasks under User Stories via interactive CLI
"""

import requests
from requests.auth import HTTPBasicAuth
import os
import sys
from datetime import datetime
from typing import Dict, Any, Optional


# ============================================================================
# CONFIGURATION
# ============================================================================

class ADOWorkItemCreator:
    """Azure DevOps Work Item Creator - handles authentication and API calls."""

    def __init__(self, organization: str = "Ops-Analytics", project: str = "Product Team", pat: str = None):
        """Initialize ADO creator with credentials."""
        self.organization = organization
        self.project = project
        self.pat = pat or os.environ.get('AZURE_DEVOPS_PAT')

        if not self.pat:
            raise ValueError("AZURE_DEVOPS_PAT not provided or set in environment")

        self.auth = HTTPBasicAuth("", self.pat)
        self.base_url = f"https://dev.azure.com/{self.organization}/{self.project}/_apis"
        self.wiql_url = f"{self.base_url}/wit/wiql?api-version=7.0"


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

    @staticmethod
    def convert_to_iso(date_str: str) -> str:
        """Convert MM/DD/YYYY HH:MM AM/PM to ISO 8601 format."""
        try:
            dt = datetime.strptime(date_str, "%m/%d/%Y %I:%M %p")
            return dt.strftime("%Y-%m-%dT%H:%M:%S")
        except:
            return date_str

    def find_work_item_by_title(self, work_item_type: str, title: str) -> Optional[Dict[str, Any]]:
        """
        Find a work item (Feature/User Story) by title.

        Args:
            work_item_type: 'Feature' or 'User Story'
            title: Title to search for (partial match)

        Returns:
            Work item details if found, None otherwise
        """
        # WIQL query to find work item
        wiql_query = {
            "query": f"""SELECT [System.Id], [System.Title], [System.State], [System.AreaPath], [System.IterationPath]
                         FROM workitems
                         WHERE [System.WorkItemType] = '{work_item_type}'
                         AND [System.Title] CONTAINS '{title}'
                         ORDER BY [System.CreatedDate] DESC"""
        }

        try:
            response = requests.post(self.wiql_url, json=wiql_query, auth=self.auth)
            response.raise_for_status()

            work_item_ids = [item["id"] for item in response.json()["workItems"]]

            if not work_item_ids:
                return None

            # Get details of first matching work item
            work_item_id = work_item_ids[0]
            work_item_url = f"{self.base_url}/wit/workitems/{work_item_id}?api-version=7.0"

            wi_response = requests.get(work_item_url, auth=self.auth)
            wi_response.raise_for_status()

            wi_data = wi_response.json()
            fields = wi_data["fields"]

            work_item_info = {
                "id": wi_data["id"],
                "title": fields.get("System.Title", "N/A"),
                "state": fields.get("System.State", "N/A"),
                "area_path": fields.get("System.AreaPath", "N/A"),
                "iteration_path": fields.get("System.IterationPath", "N/A"),
                "url": wi_data["_links"]["html"]["href"]
            }

            return work_item_info

        except Exception as e:
            return None


    def create_user_story_under_feature(
        self,
        parent_feature_id: int,
        title: str,
        area_path: str,
        iteration_path: str,
        scheduled_start: str,
        scheduled_end: str,
        estimated_effort: float,
        current_status: str,
        description: str,
        assigned_to: Optional[str] = None,
        acceptance_criteria: Optional[str] = None,
        story_points: Optional[float] = None,
        priority: int = 2,
        tags: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create User Story linked to parent Feature.

        Returns:
            Created story details or error info
        """

        # Build work item using JSON Patch format
        story_data = [
            {"op": "add", "path": "/fields/System.Title", "value": title},
            {"op": "add", "path": "/fields/System.AreaPath", "value": area_path},
            {"op": "add", "path": "/fields/System.IterationPath", "value": iteration_path},
            {"op": "add", "path": "/fields/System.Description", "value": description},
            {"op": "add", "path": "/fields/Microsoft.VSTS.Common.Priority", "value": priority},
            {"op": "add", "path": "/fields/Custom.EstimatedEffort", "value": estimated_effort},
            {"op": "add", "path": "/fields/Custom.CurrentStatus", "value": current_status},
            {"op": "add", "path": "/fields/Custom.ScheduledStart", "value": self.convert_to_iso(scheduled_start)},
            {"op": "add", "path": "/fields/Custom.ScheduleEnd", "value": self.convert_to_iso(scheduled_end)}
        ]

        # Add optional fields
        if assigned_to:
            story_data.append({"op": "add", "path": "/fields/System.AssignedTo", "value": assigned_to})
        if acceptance_criteria:
            story_data.append({"op": "add", "path": "/fields/Microsoft.VSTS.Common.AcceptanceCriteria", "value": acceptance_criteria})
        if story_points is not None:
            story_data.append({"op": "add", "path": "/fields/Microsoft.VSTS.Scheduling.StoryPoints", "value": story_points})
        if tags:
            story_data.append({"op": "add", "path": "/fields/System.Tags", "value": tags})

        # Link to parent feature
        story_data.append({
            "op": "add",
            "path": "/relations/-",
            "value": {
                "rel": "System.LinkTypes.Hierarchy-Reverse",
                "url": f"https://dev.azure.com/{self.organization}/{self.project}/_apis/wit/workItems/{parent_feature_id}"
            }
        })

        # Create work item
        create_url = f"{self.base_url}/wit/workitems/$User Story?api-version=7.0"
        headers = {"Content-Type": "application/json-patch+json"}

        response = requests.post(create_url, json=story_data, auth=self.auth, headers=headers)

        if response.status_code == 200:
            created = response.json()
            return {
                "success": True,
                "id": created["id"],
                "url": created["_links"]["html"]["href"],
                "title": created["fields"]["System.Title"]
            }
        else:
            return {"success": False, "status_code": response.status_code, "error": response.text}


    def create_task_under_user_story(
        self,
        parent_story_id: int,
        title: str,
        area_path: str,
        iteration_path: str,
        description: str = "",
        assigned_to: Optional[str] = None,
        original_estimate: Optional[float] = None,
        remaining_work: Optional[float] = None,
        priority: int = 2,
        activity: str = "Development",
        tags: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create Task linked to parent User Story.

        Returns:
            Created task details or error info
        """

        # Build task using JSON Patch format
        task_data = [
            {"op": "add", "path": "/fields/System.Title", "value": title},
            {"op": "add", "path": "/fields/System.AreaPath", "value": area_path},
            {"op": "add", "path": "/fields/System.IterationPath", "value": iteration_path},
            {"op": "add", "path": "/fields/Microsoft.VSTS.Common.Priority", "value": priority},
            {"op": "add", "path": "/fields/Microsoft.VSTS.Common.Activity", "value": activity}
        ]

        # Add optional fields
        if description:
            task_data.append({"op": "add", "path": "/fields/System.Description", "value": description})
        if assigned_to:
            task_data.append({"op": "add", "path": "/fields/System.AssignedTo", "value": assigned_to})
        if original_estimate is not None:
            task_data.append({"op": "add", "path": "/fields/Microsoft.VSTS.Scheduling.OriginalEstimate", "value": original_estimate})
        if remaining_work is not None:
            task_data.append({"op": "add", "path": "/fields/Microsoft.VSTS.Scheduling.RemainingWork", "value": remaining_work})
        if tags:
            task_data.append({"op": "add", "path": "/fields/System.Tags", "value": tags})

        # Link to parent user story
        task_data.append({
            "op": "add",
            "path": "/relations/-",
            "value": {
                "rel": "System.LinkTypes.Hierarchy-Reverse",
                "url": f"https://dev.azure.com/{self.organization}/{self.project}/_apis/wit/workItems/{parent_story_id}"
            }
        })

        # Create task
        create_url = f"{self.base_url}/wit/workitems/$Task?api-version=7.0"
        headers = {"Content-Type": "application/json-patch+json"}

        response = requests.post(create_url, json=task_data, auth=self.auth, headers=headers)

        if response.status_code == 200:
            created = response.json()
            return {
                "success": True,
                "id": created["id"],
                "url": created["_links"]["html"]["href"],
                "title": created["fields"]["System.Title"]
            }
        else:
            return {"success": False, "status_code": response.status_code, "error": response.text}


# ============================================================================
# INTERACTIVE PROMPTS
# ============================================================================

def get_input(prompt: str, default: str = None, allow_empty: bool = False) -> str:
    """Get user input with optional default value."""
    if default:
        prompt = f"{prompt} [{default}]: "
    else:
        prompt = f"{prompt}: "

    value = input(prompt).strip()

    if not value and default:
        return default
    elif not value and not allow_empty:
        print("❌ This field is required.")
        return get_input(prompt.replace(": ", "").replace(f" [{default}]", ""), default, allow_empty)

    return value


def get_float_input(prompt: str, default: float = None, allow_empty: bool = False) -> Optional[float]:
    """Get float input from user."""
    while True:
        if default is not None:
            value = input(f"{prompt} [{default}]: ").strip()
        else:
            value = input(f"{prompt}: ").strip()

        if not value:
            if allow_empty:
                return None
            elif default is not None:
                return default
            else:
                print("❌ This field is required.")
                continue

        try:
            return float(value)
        except ValueError:
            print("❌ Please enter a valid number.")


def get_int_input(prompt: str, default: int = None, min_val: int = None, max_val: int = None) -> int:
    """Get integer input from user with validation."""
    while True:
        if default is not None:
            value = input(f"{prompt} [{default}]: ").strip()
        else:
            value = input(f"{prompt}: ").strip()

        if not value and default is not None:
            return default

        try:
            num = int(value)
            if min_val is not None and num < min_val:
                print(f"❌ Value must be at least {min_val}.")
                continue
            if max_val is not None and num > max_val:
                print(f"❌ Value must be at most {max_val}.")
                continue
            return num
        except ValueError:
            print("❌ Please enter a valid integer.")


def prompt_for_user_story(creator: ADOWorkItemCreator):
    """Interactive prompt to create a User Story."""
    print("\n" + "="*60)
    print("CREATE USER STORY UNDER FEATURE")
    print("="*60 + "\n")

    # Find parent feature
    feature_title = get_input("Parent Feature title (or partial match)")
    feature = creator.find_work_item_by_title("Feature", feature_title)

    if not feature:
        print("\n⚠️  Feature not found. Please try again.")
        return

    print(f"\n📋 Enter User Story details:")
    print("-" * 60)

    # Story details
    title = get_input("Story Title")
    description = get_input("Description", allow_empty=True)
    acceptance_criteria = get_input("Acceptance Criteria (optional)", allow_empty=True)

    # Paths
    area_path = get_input("Area Path", default="Product Team\\Product Team - 2025")
    iteration_path = get_input("Iteration Path", default="Product Team\\Sprint 2025_5")

    # Scheduling
    scheduled_start = get_input("Scheduled Start (MM/DD/YYYY HH:MM AM/PM)", default="10/25/2025 9:00 AM")
    scheduled_end = get_input("Scheduled End (MM/DD/YYYY HH:MM AM/PM)", default="10/31/2025 5:00 PM")

    # Effort
    estimated_effort = get_float_input("Estimated Effort (hours)", default=8.0)
    story_points = get_float_input("Story Points (optional, press Enter to skip)", allow_empty=True)

    # Status and priority
    current_status = get_input("Current Status", default="On track")
    priority = get_int_input("Priority (1-4)", default=2, min_val=1, max_val=4)

    # Assignment and tags
    assigned_to = get_input("Assigned To (email, press Enter to skip)", allow_empty=True)
    tags = get_input("Tags (semicolon-separated, optional)", allow_empty=True)

    # Confirmation
    print(f"\n📌 Ready to create User Story '{title}' under Feature #{feature['id']}")
    confirm = get_input("Proceed? (y/n)", default="y").lower()

    if confirm != 'y':
        print("❌ Cancelled.")
        return

    # Create story
    result = creator.create_user_story_under_feature(
        parent_feature_id=feature['id'],
        title=title,
        area_path=area_path,
        iteration_path=iteration_path,
        scheduled_start=scheduled_start,
        scheduled_end=scheduled_end,
        estimated_effort=estimated_effort,
        current_status=current_status,
        description=description,
        assigned_to=assigned_to if assigned_to else None,
        acceptance_criteria=acceptance_criteria if acceptance_criteria else None,
        story_points=story_points,
        priority=priority,
        tags=tags if tags else None
    )

    if result['success']:
        print(f"\n🎉 Success! Story #{result['id']} created under Feature #{feature['id']}")
        print(f"   URL: {result['url']}")


def prompt_for_task(creator: ADOWorkItemCreator):
    """Interactive prompt to create a Task."""
    print("\n" + "="*60)
    print("CREATE TASK UNDER USER STORY")
    print("="*60 + "\n")

    # Find parent user story
    story_title = get_input("Parent User Story title (or partial match)")
    user_story = creator.find_work_item_by_title("User Story", story_title)

    if not user_story:
        print("\n⚠️  User Story not found. Please try again.")
        return

    print(f"\n📋 Enter Task details:")
    print("-" * 60)

    # Task details
    title = get_input("Task Title")
    description = get_input("Description (optional)", allow_empty=True)

    # Paths
    area_path = get_input("Area Path", default="Product Team\\Product Team - 2025")
    iteration_path = get_input("Iteration Path", default="Product Team\\Sprint 2025_5")

    # Effort
    original_estimate = get_float_input("Original Estimate (hours, optional)", allow_empty=True)
    remaining_work = get_float_input("Remaining Work (hours, optional)", allow_empty=True)

    # Activity and priority
    activity = get_input("Activity", default="Development")
    priority = get_int_input("Priority (1-4)", default=2, min_val=1, max_val=4)

    # Assignment and tags
    assigned_to = get_input("Assigned To (email, press Enter to skip)", allow_empty=True)
    tags = get_input("Tags (semicolon-separated, optional)", allow_empty=True)

    # Confirmation
    print(f"\n📌 Ready to create Task '{title}' under User Story #{user_story['id']}")
    confirm = get_input("Proceed? (y/n)", default="y").lower()

    if confirm != 'y':
        print("❌ Cancelled.")
        return

    # Create task
    result = creator.create_task_under_user_story(
        parent_story_id=user_story['id'],
        title=title,
        area_path=area_path,
        iteration_path=iteration_path,
        description=description if description else "",
        assigned_to=assigned_to if assigned_to else None,
        original_estimate=original_estimate,
        remaining_work=remaining_work,
        priority=priority,
        activity=activity,
        tags=tags if tags else None
    )

    if result['success']:
        print(f"\n🎉 Success! Task #{result['id']} created under User Story #{user_story['id']}")
        print(f"   URL: {result['url']}")


# ============================================================================
# MAIN MENU
# ============================================================================

def main():
    """Main interactive menu."""
    # Initialize ADO creator
    try:
        creator = ADOWorkItemCreator()
    except ValueError as e:
        print(f"❌ Configuration error: {e}")
        sys.exit(1)

    while True:
        print("\n" + "="*60)
        print("AZURE DEVOPS WORK ITEM CREATOR")
        print("="*60)
        print("\nWhat would you like to create?")
        print("  1. User Story (under Feature)")
        print("  2. Task (under User Story)")
        print("  3. Exit")

        choice = get_input("\nSelect option (1-3)", default="1")

        if choice == "1":
            prompt_for_user_story(creator)
        elif choice == "2":
            prompt_for_task(creator)
        elif choice == "3":
            print("\n👋 Goodbye!")
            break
        else:
            print("❌ Invalid option. Please select 1, 2, or 3.")

        # Ask if user wants to continue
        if choice in ["1", "2"]:
            continue_prompt = get_input("\nCreate another work item? (y/n)", default="n").lower()
            if continue_prompt != 'y':
                print("\n👋 Goodbye!")
                break


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Interrupted. Goodbye!")
        sys.exit(0)
