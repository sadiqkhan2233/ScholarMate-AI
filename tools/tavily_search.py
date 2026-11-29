"""Searches the web using Tavily."""
from tavily import TavilyClient
from config.settings import get_secret


def search_web(query, max_results=5):
    key = get_secret("TAVILY_API_KEY")
    if not key:
        raise ValueError("TAVILY_API_KEY is missing. Check your Secrets.")
    client = TavilyClient(api_key=key)
    response = client.search(query=query, max_results=max_results, search_depth="basic")
    results = response.get("results", [])
    return [
        {"title": r.get("title"), "url": r.get("url"), "content": r.get("content")}
        for r in results
    ]
