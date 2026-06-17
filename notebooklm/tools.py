from langchain_community.tools.tavily_search import TavilySearchResults


def build_search_tool(max_results: int = 5, search_depth: str = "advanced") -> TavilySearchResults:
    return TavilySearchResults(max_results=max_results, search_depth=search_depth)
