"""
Thinking Steps Manager
Manages the 5-step thinking process for query execution
"""
from typing import Dict


class ThinkingStepsManager:
    """Manages thinking steps throughout query execution"""

    @staticmethod
    def initialize() -> Dict:
        """Initialize the 5 thinking steps with loading states"""
        return {
            'step1': '**Step 1: Classify Intent**\n⏳ Analyzing user query...',
            'step2': '**Step 2: Extract Parameters**\n⏳ Extracting filters...',
            'step3': '**Step 3: Route Query**\n⏳ Determining query type...',
            'step4': '**Step 4: Apply Filters**\n⏳ Applying filters...',
            'step5': '**Step 5: Execute & Return**\n⏳ Running query...'
        }

    @staticmethod
    def update_step1_intent(user_input: str) -> str:
        """Update step 1 with intent classification"""
        return f"**Step 1: Classify Intent**\n✅ Intent: `query`\n📝 User query: \"{user_input[:50]}...\""

    @staticmethod
    def update_step2_params(params: Dict) -> str:
        """Update step 2 with extracted parameters"""
        param_list = []
        if params.get('assignee'):
            param_list.append(f"Assignee: `{params['assignee']}`")
        if params.get('work_item_type'):
            param_list.append(f"Type: `{params['work_item_type']}`")
        if params.get('status'):
            param_list.append(f"Status: `{params['status']}`")
        if params.get('time_filter'):
            param_list.append(f"Filter: `{params['time_filter']}`")

        if param_list:
            return f"**Step 2: Extract Parameters**\n✅ Extracted: {', '.join(param_list)}"
        else:
            return "**Step 2: Extract Parameters**\n✅ No specific filters (will show all)"

    @staticmethod
    def update_step3_routing(route_name: str, param: str = None) -> str:
        """Update step 3 with routing information"""
        if param:
            return f"**Step 3: Route Query**\n✅ Routing to: `{route_name}('{param}')`"
        else:
            return f"**Step 3: Route Query**\n✅ Routing to: `{route_name}()`"

    @staticmethod
    def update_step3_no_match() -> str:
        """Update step 3 when no matching pattern found"""
        return "**Step 3: Route Query**\n⚠️ No matching query pattern found"

    @staticmethod
    def update_step4_filters(filters_description: str) -> str:
        """Update step 4 with applied filters"""
        return f"**Step 4: Apply Filters**\n✅ Filters: {filters_description}"

    @staticmethod
    def update_step4_no_filters() -> str:
        """Update step 4 when no filters are applied"""
        return "**Step 4: Apply Filters**\n✅ No filters applied (showing all records)"

    @staticmethod
    def update_step4_failed() -> str:
        """Update step 4 when query build fails"""
        return "**Step 4: Apply Filters**\n⚠️ Cannot build query - unclear intent"

    @staticmethod
    def update_step5_success(result_count: int, result_type: str) -> str:
        """Update step 5 with successful execution"""
        return f"**Step 5: Execute & Return**\n✅ Query executed successfully\n📊 {result_type}"

    @staticmethod
    def update_step5_help() -> str:
        """Update step 5 when showing help"""
        return "**Step 5: Execute & Return**\n⚠️ Showing help instead"

    @staticmethod
    def update_step3_error(error: str) -> str:
        """Update step 3 with error"""
        return f"**Step 3: Route Query**\n❌ Error: {error}"

    @staticmethod
    def update_step4_error() -> str:
        """Update step 4 with error"""
        return "**Step 4: Apply Filters**\n❌ Failed"

    @staticmethod
    def update_step5_error() -> str:
        """Update step 5 with error"""
        return "**Step 5: Execute & Return**\n❌ Query failed"
