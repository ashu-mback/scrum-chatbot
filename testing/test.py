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