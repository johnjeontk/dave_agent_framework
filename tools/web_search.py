"""
Web Search Tool — Fetches latest info from the web using DuckDuckGo.
Free and requires no API key.
"""
from duckduckgo_search import DDGS
from datetime import datetime


class WebSearchTool:
    """Searches the web for up-to-date information."""

    def __init__(self, max_results: int = 10):
        self.max_results = max_results

    def search(self, query: str, num_results: int = None) -> list[dict]:
        """
        Perform a web search and return results.

        Returns:
            [{"title": "...", "url": "...", "snippet": "...", "date": "..."}, ...]
        """
        if num_results is None:
            num_results = self.max_results
        try:
            results = []
            with DDGS() as ddgs:
                for r in ddgs.text(query, max_results=num_results):
                    results.append({
                        "title": r.get("title", ""),
                        "url": r.get("href", ""),
                        "snippet": r.get("body", ""),
                        "date": r.get("date", ""),
                    })
            return results
        except Exception as e:
            print(f"[Search Error] {str(e)}")
            return []

    def search_and_summarize(self, query: str, num_results: int = None) -> str:
        """Return search results as a single formatted text block."""
        results = self.search(query, num_results)
        if not results:
            return f"No results found for '{query}'."

        parts = [
            f"=== Search Results for '{query}' ({len(results)} items) ===",
            f"Searched at: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n",
        ]
        for i, r in enumerate(results, 1):
            parts.append(
                f"[{i}] {r['title']}\n"
                f"    URL: {r['url']}\n"
                f"    Content: {r['snippet']}\n"
            )
        return "\n".join(parts)
