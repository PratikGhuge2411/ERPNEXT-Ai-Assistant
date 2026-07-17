import requests
import frappe


def run_web_search(search_query):
    """
    Free web search using DuckDuckGo's Instant Answer API.
    No API key required. Coverage is limited compared to Google/Bing —
    works best for facts, definitions, and well-known entities.
    For production-grade search, swap this for SerpAPI, Serper.dev,
    or Google Custom Search (all require a paid/API-key setup).
    """
    try:
        response = requests.get(
            "https://api.duckduckgo.com/",
            params={
                "q": search_query,
                "format": "json",
                "no_redirect": 1,
                "no_html": 1,
                "skip_disambig": 1
            },
            timeout=10
        )
        data = response.json()

        answer = (
            data.get("AbstractText")
            or data.get("Answer")
            or ""
        )

        if not answer and data.get("RelatedTopics"):
            first_topic = data["RelatedTopics"][0]
            answer = first_topic.get("Text", "")

        if not answer:
            answer = "I couldn't find a direct answer to that online."

        return {
            "web_search": True,
            "query": search_query,
            "answer": answer,
            "source": data.get("AbstractURL", "")
        }

    except requests.exceptions.Timeout:
        frappe.log_error("Web search timed out", "AI Assistant")
        return {"web_search": True, "query": search_query, "answer": "Search timed out. Try again.", "source": ""}

    except Exception as e:
        frappe.log_error(str(e), "AI Assistant web search error")
        return {"web_search": True, "query": search_query, "answer": "Web search failed.", "source": ""}