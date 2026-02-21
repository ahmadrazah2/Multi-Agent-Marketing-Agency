"""
tools.py
--------
Custom CrewAI tools for the Marketing Agency.
Currently provides a real-time Google Search tool powered by SerpAPI.
"""

import os
from crewai.tools import tool
from serpapi import GoogleSearch


@tool("Google Search")
def search_google(query: str) -> str:
    """
    Search Google in real-time using SerpAPI.
    Use this tool to research market trends, competitors, or any topic
    that requires up-to-date information from the web.

    Args:
        query: The search query string to look up on Google.

    Returns:
        A formatted string containing the top organic search results
        with titles, links, and snippets.
    """
    api_key = os.getenv("SERPAPI_API_KEY")
    if not api_key:
        return "Error: SERPAPI_API_KEY is not set in the environment variables."

    params = {
        "engine": "google",
        "q": query,
        "hl": "en",
        "gl": "us",
        "num": 5,  # Fetch top 5 results
        "api_key": api_key,
    }

    search = GoogleSearch(params)
    results = search.get_dict()

    organic_results = results.get("organic_results", [])
    if not organic_results:
        return f"No results found for query: '{query}'"

    formatted = []
    for i, result in enumerate(organic_results, 1):
        title = result.get("title", "No title")
        link = result.get("link", "No link")
        snippet = result.get("snippet", "No snippet available.")
        formatted.append(f"{i}. **{title}**\n   URL: {link}\n   {snippet}")

    return "\n\n".join(formatted)
