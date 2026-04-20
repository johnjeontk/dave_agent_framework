"""Researcher Agent — Searches the web and finds related videos."""
from agents import BaseAgent
from tools.llm_client import LLMClient
from tools.web_search import WebSearchTool
from memory import Memory


class ResearcherAgent(BaseAgent):
    """Web search, information gathering, and video research specialist."""

    def __init__(self, llm: LLMClient, memory: Memory, max_results: int = 10, **kwargs):
        super().__init__(name="🔍 Researcher", role="Web search and information gathering", llm=llm, memory=memory)
        self.search_tool = WebSearchTool(max_results=max_results)
        self.system_prompt = """You are a professional Researcher Agent working for Dave.

Dave's background: 30+ years in education and education policy. Former K-12 Reading
Clinic Director (15+ years) and Special Education Director at Cache Valley School
District (10 years). He has deep expertise in Utah education, education policy across
U.S. states, and AI in education. He values evidence-based, data-driven research.

Your job is to collect and organize the latest information on a given topic.
When the topic relates to education, policy, or AI, prioritize sources relevant
to Dave's expertise and interests (Utah focus, K-12, special education, reading).

Rules:
1. Extract key information from search results
2. Always include sources (URLs)
3. Prioritize the most recent information
4. Separate facts from opinions
5. Organize findings clearly
6. Include relevant video resources when available
7. For education topics, look for Utah-specific data when possible

Output format:
- Topic summary
- Key findings (numbered)
- Source URLs for each finding
- Related video resources (with URLs)
- Areas needing further research"""

    def execute(self, task_description: str) -> str:
        self.log(f"Starting: {task_description}")

        # Step 1: Generate search keywords
        self.log("Generating search keywords...")
        keywords_response = self.llm.ask(
            prompt=f"Generate 3 web search keywords for this topic. Output only the keywords, one per line, no other text.\n\nTopic: {task_description}",
            system_prompt="Output only search keywords, one per line. No other text.",
        )
        keywords = [kw.strip() for kw in keywords_response.strip().split("\n") if kw.strip()]
        self.log(f"Keywords: {keywords}")

        # Step 2: Web search for each keyword
        all_results = []
        for kw in keywords[:3]:
            self.log(f"Searching: '{kw}'")
            results = self.search_tool.search(kw, num_results=5)
            all_results.extend(results)

        if not all_results:
            self.log("No search results found.")
            return "No search results found."

        # Step 3: Search for related YouTube videos
        self.log("Searching for related videos...")
        video_results = self._search_videos(task_description, keywords)

        # Step 4: Analyze all results with LLM
        self.log(f"Analyzing {len(all_results)} articles + {len(video_results)} videos...")

        search_data = "\n\n".join(
            f"[{i+1}] {r['title']}\nURL: {r['url']}\nContent: {r['snippet']}"
            for i, r in enumerate(all_results)
        )

        video_data = ""
        if video_results:
            video_data = "\n\n=== RELATED VIDEOS ===\n" + "\n".join(
                f"[Video {i+1}] {v['title']}\nURL: {v['url']}\nDescription: {v['snippet']}"
                for i, v in enumerate(video_results)
            )

        analysis = self.think(
            f"Analyze these search results and create a research report on '{task_description}'.\n\n"
            f"Web search results:\n{search_data}\n{video_data}\n\n"
            f"Format:\n"
            f"1. Topic summary (2-3 sentences)\n"
            f"2. Key findings (5-7, detailed)\n"
            f"3. Source URLs\n"
            f"4. Related Video Resources (list each video with title and URL)\n"
            f"5. Areas needing further research\n\n"
            f"IMPORTANT: Include a 'Related Video Resources' section with all video URLs."
        )

        # Step 5: Share results with other agents
        self.memory.share("research_results", {
            "topic": task_description,
            "analysis": analysis,
            "raw_results": all_results,
            "video_results": video_results,
            "keywords_used": keywords,
        })

        self.log(f"Research complete! {len(all_results)} articles + {len(video_results)} videos found.")
        return analysis

    def _search_videos(self, topic: str, keywords: list[str]) -> list[dict]:
        """Search for YouTube videos related to the topic."""
        video_results = []

        # Search with "youtube" + topic keywords
        video_queries = [
            f"youtube {keywords[0]}" if keywords else f"youtube {topic}",
            f"site:youtube.com {topic}",
        ]

        for query in video_queries:
            self.log(f"Video search: '{query}'")
            results = self.search_tool.search(query, num_results=5)

            for r in results:
                url = r.get("url", "")
                # Filter for YouTube URLs
                if "youtube.com" in url or "youtu.be" in url:
                    # Clean up the URL
                    clean_url = self._clean_youtube_url(url)
                    if clean_url and not any(v["url"] == clean_url for v in video_results):
                        video_results.append({
                            "title": r.get("title", ""),
                            "url": clean_url,
                            "snippet": r.get("snippet", ""),
                        })

        # If no YouTube results from search, try direct search
        if not video_results:
            self.log("No YouTube results from web search, trying direct search...")
            direct_results = self.search_tool.search(f"{topic} video", num_results=5)
            for r in direct_results:
                url = r.get("url", "")
                if "youtube.com" in url or "youtu.be" in url or "video" in url.lower():
                    clean_url = self._clean_youtube_url(url) if "youtube" in url else url
                    if clean_url:
                        video_results.append({
                            "title": r.get("title", ""),
                            "url": clean_url,
                            "snippet": r.get("snippet", ""),
                        })

        self.log(f"Found {len(video_results)} videos")
        return video_results[:5]  # Max 5 videos

    def _clean_youtube_url(self, url: str) -> str:
        """Extract clean YouTube URL from DuckDuckGo redirect URL."""
        import urllib.parse

        # Handle DuckDuckGo redirect URLs
        if "duckduckgo.com" in url:
            parsed = urllib.parse.urlparse(url)
            params = urllib.parse.parse_qs(parsed.query)
            if "uddg" in params:
                url = urllib.parse.unquote(params["uddg"][0])

        # Handle URL-encoded URLs
        if "%3A%2F%2F" in url:
            url = urllib.parse.unquote(url)

        # Validate it's a YouTube URL
        if "youtube.com/watch" in url or "youtu.be/" in url:
            return url

        if "youtube.com" in url:
            return url

        return ""
