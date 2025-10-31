#!/usr/bin/env python3
"""
Azure DevOps Data Fetcher
Fetches tasks, user stories, and work item hierarchy from Azure DevOps.
Generates comprehensive CSV reports with Epic->Feature->Story->Task relationships.
"""

import requests
import pandas as pd
from requests.auth import HTTPBasicAuth
import os
from datetime import datetime
from collections import defaultdict
from tqdm import tqdm
import sys


class ADODataFetcher:
    def __init__(self, organization, project, pat, area_path_filter):
        self.organization = organization
        self.project = project
        self.pat = pat
        self.area_path_filter = area_path_filter
        self.auth = HTTPBasicAuth("", pat)
        self.base_url = f"https://dev.azure.com/{organization}/{project}/_apis"
        self.wiql_url = f"{self.base_url}/wit/wiql?api-version=7.0"
        self.timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        self.epics = []
        self.features = []
        self.user_stories = []
        self.work_item_lookup = {}
        self.child_to_parent = {}
        self.parent_to_children = defaultdict(list)

    def fetch_work_items(self, work_type, max_items=None):
        query = {"query": f"SELECT [System.Id] FROM workitems WHERE [System.WorkItemType] = '{work_type}' ORDER BY [System.CreatedDate] DESC"}
        resp = requests.post(self.wiql_url, json=query, auth=self.auth)
        resp.raise_for_status()
        ids = [item["id"] for item in resp.json()["workItems"]]
        if max_items:
            ids = ids[:max_items]
        items = []
        for i in tqdm(range(0, len(ids), 200), desc=f"Fetching {work_type}"):
            ids_str = ",".join(map(str, ids[i:i+200]))
            url = f"{self.base_url}/wit/workitems?ids={ids_str}&$expand=relations&api-version=7.0"
            batch = requests.get(url, auth=self.auth)
            if batch.status_code == 200:
                items.extend(batch.json()["value"])
        return items

    def fetch_hierarchy(self):
        print("Fetching all work items...")
        self.epics = self.fetch_work_items("Epic")
        self.features = self.fetch_work_items("Feature")
        self.user_stories = self.fetch_work_items("User Story")

        for item in self.epics + self.features + self.user_stories:
            self.work_item_lookup[item["id"]] = item

        print("Building relationships...")
        for item in tqdm(self.epics + self.features + self.user_stories, desc="Building relationships"):
            for rel in item.get("relations", []):
                if rel.get("rel") == "System.LinkTypes.Hierarchy-Reverse":
                    parent_id = int(rel["url"].split("/")[-1])
                    self.child_to_parent[item["id"]] = parent_id
                elif rel.get("rel") == "System.LinkTypes.Hierarchy-Forward":
                    child_id = int(rel["url"].split("/")[-1])
                    self.parent_to_children[item["id"]].append(child_id)

        print(f"Loaded {len(self.epics)} epics, {len(self.features)} features, {len(self.user_stories)} stories")
        print(f"Built lookup with {len(self.work_item_lookup)} work items")

    def fetch_tasks(self):
        wiql_query = {"query": "SELECT [System.Id] FROM workitems WHERE [System.WorkItemType] = 'Task' ORDER BY [System.CreatedDate] DESC"}
        response = requests.post(self.wiql_url, json=wiql_query, auth=self.auth)
        response.raise_for_status()
        task_ids = [item["id"] for item in response.json()["workItems"]]

        all_tasks = []
        for i in tqdm(range(0, len(task_ids), 200), desc="Fetching task batches"):
            ids_str = ",".join(map(str, task_ids[i:i+200]))
            url = f"{self.base_url}/wit/workitems?ids={ids_str}&$expand=relations&api-version=7.0"
            batch = requests.get(url, auth=self.auth)
            if batch.status_code == 200:
                all_tasks.extend(batch.json()["value"])

        print("Building task parent relationships...")
        for item in all_tasks:
            for rel in item.get("relations", []):
                if rel.get("rel") == "System.LinkTypes.Hierarchy-Reverse":
                    parent_id = int(rel["url"].split("/")[-1])
                    self.child_to_parent[item["id"]] = parent_id

        missing_parents = []
        tasks_data = []
        for item in tqdm(all_tasks, desc="Processing tasks"):
            fields = item["fields"]
            if self.area_path_filter not in fields.get("System.AreaPath", ""):
                continue

            epic_id = epic_title = feature_id = feature_title = story_id = story_title = ""

            task_parent_id = self.child_to_parent.get(item["id"])
            if task_parent_id:
                if task_parent_id in self.work_item_lookup:
                    story = self.work_item_lookup[task_parent_id]
                    if story["fields"].get("System.WorkItemType") == "User Story":
                        story_id = task_parent_id
                        story_title = story["fields"].get("System.Title", "")

                        story_parent_id = self.child_to_parent.get(story_id)
                        if story_parent_id and story_parent_id in self.work_item_lookup:
                            feature = self.work_item_lookup[story_parent_id]
                            if feature["fields"].get("System.WorkItemType") == "Feature":
                                feature_id = story_parent_id
                                feature_title = feature["fields"].get("System.Title", "")

                                feature_parent_id = self.child_to_parent.get(feature_id)
                                if feature_parent_id and feature_parent_id in self.work_item_lookup:
                                    epic = self.work_item_lookup[feature_parent_id]
                                    if epic["fields"].get("System.WorkItemType") == "Epic":
                                        epic_id = feature_parent_id
                                        epic_title = epic["fields"].get("System.Title", "")
                else:
                    missing_parents.append({"task_id": item["id"], "parent_id": task_parent_id})

            tasks_data.append({
                "Epic ID": epic_id,
                "Epic Title": epic_title,
                "Feature ID": feature_id,
                "Feature Title": feature_title,
                "User Story ID": story_id,
                "User Story Title": story_title,
                "Task ID": item["id"],
                "Task Title": fields.get("System.Title", "N/A"),
                "State": fields.get("System.State", "N/A"),
                "Assigned To": fields.get("System.AssignedTo", {}).get("displayName", "Unassigned"),
                "Sprint": fields.get("System.IterationPath", "").split("\\")[-1],
                "Iteration Path": fields.get("System.IterationPath", "N/A"),
                "Area Path": fields.get("System.AreaPath", "N/A"),
                "Original Estimate (Hours)": fields.get("Microsoft.VSTS.Scheduling.OriginalEstimate", 0) or 0,
                "Remaining Work (Hours)": fields.get("Microsoft.VSTS.Scheduling.RemainingWork", 0) or 0,
                "Completed Work (Hours)": fields.get("Microsoft.VSTS.Scheduling.CompletedWork", 0) or 0,
                "Priority": fields.get("Microsoft.VSTS.Common.Priority", "N/A"),
                "Activity": fields.get("Microsoft.VSTS.Common.Activity", "N/A"),
                "Created Date": fields.get("System.CreatedDate", "N/A")[:10] if fields.get("System.CreatedDate") else "N/A",
                "Activated Date": fields.get("Microsoft.VSTS.Common.ActivatedDate", "N/A")[:10] if fields.get("Microsoft.VSTS.Common.ActivatedDate") else "N/A",
                "Closed Date": fields.get("Microsoft.VSTS.Common.ClosedDate", "N/A")[:10] if fields.get("Microsoft.VSTS.Common.ClosedDate") else "N/A",
                "Tags": fields.get("System.Tags", ""),
                "Description": fields.get("System.Description", "")
            })

        tasks_df = pd.DataFrame(tasks_data)

        # Save directly to data folder
        os.makedirs('data', exist_ok=True)
        tasks_df.to_csv('data/tasks.csv', index=False)
        print(f"[OK] Saved data/tasks.csv ({len(tasks_df)} tasks)")

        if missing_parents:
            print(f"WARNING: {len(missing_parents)} tasks have parents not in lookup")
            print(f"Missing parent IDs: {[p['parent_id'] for p in missing_parents[:10]]}")
        orphaned_tasks = len([t for t in tasks_data if not t["User Story ID"]])
        print(f"Tasks without User Story parent: {orphaned_tasks}")

        return tasks_df

    def process_stories(self):
        stories_data = []
        for item in tqdm(self.user_stories, desc="Processing stories"):
            fields = item["fields"]
            if self.area_path_filter not in fields.get("System.AreaPath", ""):
                continue

            stories_data.append({
                "ID": item["id"],
                "Title": fields.get("System.Title", "N/A"),
                "State": fields.get("System.State", "N/A"),
                "Assigned To": fields.get("System.AssignedTo", {}).get("displayName", "Unassigned"),
                "Sprint": fields.get("System.IterationPath", "").split("\\")[-1],
                "Iteration Path": fields.get("System.IterationPath", "N/A"),
                "Story Points": fields.get("Microsoft.VSTS.Scheduling.StoryPoints", 0) or 0,
                "Priority": fields.get("Microsoft.VSTS.Common.Priority", "N/A"),
                "Original Estimate (Hours)": fields.get("Microsoft.VSTS.Scheduling.OriginalEstimate", 0) or 0,
                "Remaining Work (Hours)": fields.get("Microsoft.VSTS.Scheduling.RemainingWork", 0) or 0,
                "Completed Work (Hours)": fields.get("Microsoft.VSTS.Scheduling.CompletedWork", 0) or 0,
                "Created Date": fields.get("System.CreatedDate", "N/A")[:10] if fields.get("System.CreatedDate") else "N/A",
                "Closed Date": fields.get("Microsoft.VSTS.Common.ClosedDate", "N/A")[:10] if fields.get("Microsoft.VSTS.Common.ClosedDate") else "N/A",
                "Activated Date": fields.get("Microsoft.VSTS.Common.ActivatedDate", "N/A")[:10] if fields.get("Microsoft.VSTS.Common.ActivatedDate") else "N/A",
                "Resolved Date": fields.get("Microsoft.VSTS.Common.ResolvedDate", "N/A")[:10] if fields.get("Microsoft.VSTS.Common.ResolvedDate") else "N/A",
                "Area Path": fields.get("System.AreaPath", "N/A"),
                "Tags": fields.get("System.Tags", ""),
                "Risk": fields.get("Microsoft.VSTS.Common.Risk", "N/A"),
                "Value Area": fields.get("Microsoft.VSTS.Common.ValueArea", "N/A")
            })

        stories_df = pd.DataFrame(stories_data)

        # Save directly to data folder
        os.makedirs('data', exist_ok=True)
        stories_df.to_csv('data/stories.csv', index=False)
        print(f"[OK] Saved data/stories.csv ({len(stories_df)} stories)")

        return stories_df

    def build_hierarchy(self):
        epic_lookup = {item["id"]: item for item in self.epics}
        feature_lookup = {item["id"]: item for item in self.features}
        story_lookup = {item["id"]: item for item in self.user_stories}

        hierarchy_rows = []
        for epic in tqdm(self.epics, desc="Building hierarchy"):
            epic_fields = epic["fields"]
            if self.area_path_filter not in epic_fields.get("System.AreaPath", ""):
                continue

            for feature_id in self.parent_to_children.get(epic["id"], []):
                if feature_id not in feature_lookup:
                    continue
                feature = feature_lookup[feature_id]
                feature_fields = feature["fields"]

                for story_id in self.parent_to_children.get(feature_id, []):
                    if story_id not in story_lookup:
                        continue
                    story = story_lookup[story_id]
                    story_fields = story["fields"]

                    hierarchy_rows.append({
                        "Epic ID": epic["id"],
                        "Epic Title": epic_fields.get("System.Title", "N/A"),
                        "Epic State": epic_fields.get("System.State", "N/A"),
                        "Feature ID": feature_id,
                        "Feature Title": feature_fields.get("System.Title", "N/A"),
                        "Feature State": feature_fields.get("System.State", "N/A"),
                        "Story ID": story_id,
                        "Story Title": story_fields.get("System.Title", "N/A"),
                        "Story State": story_fields.get("System.State", "N/A"),
                        "Story Assigned To": story_fields.get("System.AssignedTo", {}).get("displayName", "Unassigned"),
                        "Area Path": story_fields.get("System.AreaPath", "N/A"),
                        "Iteration Path": story_fields.get("System.IterationPath", "N/A"),
                        "Story URL": f"https://dev.azure.com/{self.organization}/{self.project}/_workitems/edit/{story_id}"
                    })

        hierarchy_df = pd.DataFrame(hierarchy_rows)

        # Save directly to data folder
        os.makedirs('data', exist_ok=True)
        hierarchy_df.to_csv('data/hierarchy.csv', index=False)
        print(f"[OK] Saved data/hierarchy.csv ({len(hierarchy_df)} hierarchy entries)")

        return hierarchy_df

def main():
    organization = "Ops-Analytics"
    project = "Product Team"
    pat = os.environ.get('AZURE_DEVOPS_PAT')
    area_path_filter = "Product Team\\Product Team - 2025"

    if not pat:
        print("ERROR: AZURE_DEVOPS_PAT environment variable not set")
        sys.exit(1)

    print(f"Organization: {organization}")
    print(f"Project: {project}")
    print(f"Area Path Filter: {area_path_filter}\n")

    fetcher = ADODataFetcher(organization, project, pat, area_path_filter)

    fetcher.fetch_hierarchy()
    tasks_df = fetcher.fetch_tasks()
    stories_df = fetcher.process_stories()
    hierarchy_df = fetcher.build_hierarchy()

    print("\n" + "="*80)
    print("SUCCESS: Data fetching complete!")
    print("="*80)
    print("Files saved in data/ folder:")
    print("  [OK] data/tasks.csv")
    print("  [OK] data/stories.csv")
    print("  [OK] data/hierarchy.csv")
    print("="*80)


if __name__ == "__main__":
    main()
