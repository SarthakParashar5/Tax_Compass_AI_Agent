"""
Tax Compass — CRAG Web Search Fallback Node

Triggered when the relevance grader determines that the
retrieved vector store documents are irrelevant to the
user's query.  Searches authoritative Australian tax
websites (ATO, legislation.gov.au) via Tavily API.

This is the "corrective" part of CRAG — when the local
knowledge base doesn't have the answer, we search the web
for authoritative sources instead of hallucinating.
"""

from loguru import logger

from app.config import TAVILY_API_KEY


def _extract_user_query(messages: list) -> str:
    """Extract the latest human message content."""
    for msg in reversed(messages):
        if hasattr(msg, "type") and msg.type == "human":
            return msg.content
        elif isinstance(msg, tuple) and msg[0] == "user":
            return msg[1]
    return ""


def web_search_node(state: dict) -> dict:
    """
    CRAG Web Search Fallback — searches authoritative Australian
    tax websites when the vectorstore doesn't have relevant docs.

    Search Strategy:
    - Restricts to authoritative domains (ato.gov.au, legislation.gov.au)
    - Prefixes query with "Australian tax law:" for domain focus
    - Falls back gracefully if Tavily API is unavailable

    Returns updated state with:
    - retrieved_context: str (web search results formatted as context)
    - sources: list[dict] (structured source metadata)
    - web_search_used: bool (True)
    """
    messages = state.get("messages", [])
    user_query = _extract_user_query(messages)

    if not user_query:
        logger.warning("⚠️  Web search: no user query found")
        return {
            "retrieved_context": "",
            "web_search_used": True,
            "sources": [],
        }

    logger.info(f"🌐 CRAG Web Search fallback for: {user_query[:80]}…")

    # ── Check if Tavily API key is configured ──
    if not TAVILY_API_KEY:
        logger.warning(
            "⚠️  TAVILY_API_KEY not set — web search fallback disabled. "
            "Agent will proceed without supplementary context."
        )
        return {
            "retrieved_context": (
                "Web search fallback is not configured. "
                "Responding based on general knowledge — "
                "authoritative source verification was not possible."
            ),
            "web_search_used": True,
            "sources": [],
        }

    try:
        from tavily import TavilyClient

        client = TavilyClient(api_key=TAVILY_API_KEY)
        search_query = f"Australian tax law: {user_query}"
        
        response = client.search(
            query=search_query,
            search_depth="advanced",
            max_results=3,
            include_domains=[
                "ato.gov.au",
                "legislation.gov.au",
                "classic.austlii.edu.au",
                "treasury.gov.au",
            ]
        )

        results = response.get("results", [])

        if not results:
            logger.info("🌐 Web search returned no results")
            return {
                "retrieved_context": (
                    "Web search did not return relevant results for this query. "
                    "Responding based on general knowledge."
                ),
                "web_search_used": True,
                "sources": [],
            }

        # ── Format results as context passages ──
        passages = []
        sources = []

        for r in results:
            url = r.get("url", "Unknown URL")
            content = r.get("content", "")

            if not content:
                continue

            passages.append(
                f"[Source: {url} | Topic: web_search | "
                f"Relevance: Web Result [Web Search]]\n{content}"
            )

            snippet = content.strip()[:200] + ("…" if len(content.strip()) > 200 else "")
            sources.append({
                "source": url,
                "topic": "web_search",
                "relevance_score": 85.0,
                "type": "web_search",
                "snippet": snippet,
            })

        web_context = "\n\n---\n\n".join(passages)

        logger.info(
            f"🌐 Web search returned {len(passages)} results from "
            f"authoritative sources"
        )

        return {
            "retrieved_context": web_context,
            "web_search_used": True,
            "sources": sources,
        }

    except ImportError:
        logger.error(
            "❌ tavily-python not installed. "
            "Run: pip install tavily-python"
        )
        return {
            "retrieved_context": (
                "Web search dependency not available. "
                "Responding based on general knowledge."
            ),
            "web_search_used": True,
            "sources": [],
        }
    except Exception as e:
        logger.error(f"❌ Web search failed: {e}")
        return {
            "retrieved_context": (
                "Web search encountered an error. "
                "Responding based on general knowledge."
            ),
            "web_search_used": True,
            "sources": [],
        }
