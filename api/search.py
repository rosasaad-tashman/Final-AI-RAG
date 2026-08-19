"""
Vercel serverless function: GET /api/search?q=fractions&collection=...

Wraps the same core_search.search() used by the command-line tool, so
results are identical either way.
"""

import json
import os
import sys
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

# Make the repo root importable so `import core_search` works when this
# file is executed from within api/ by Vercel's Python runtime.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from core_search import search  # noqa: E402


def enhance_with_claude(query, results):
    """
    Ask Claude to pick the best match from the keyword-search results and
    explain why in plain language. Returns None if no API key is configured
    or the call fails, so search still works without this feature.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key or not results:
        return None

    try:
        import anthropic
    except ImportError:
        return None

    # Keep the prompt small: only send the fields Claude needs to reason about.
    trimmed = [
        {
            "name": r["name"],
            "type": r["type"],
            "collection": r["collection"],
            "description": r.get("description"),
            "category": r.get("category"),
        }
        for r in results[:10]
    ]

    try:
        client = anthropic.Anthropic(api_key=api_key)
        message = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=300,
            messages=[{
                "role": "user",
                "content": (
                    f"A teacher searched an icon/slide catalog for '{query}' and got these "
                    f"candidate results (JSON):\n\n{json.dumps(trimmed)}\n\n"
                    "In 2-3 sentences, say which single result is the best match and why. "
                    "If none are a good fit, say so plainly."
                ),
            }],
        )
        text_blocks = [b.text for b in message.content if b.type == "text"]
        return "\n".join(text_blocks).strip() or None
    except Exception:
        # Fail quietly -- keyword search results still get returned either way.
        return None


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        query = params.get("q", [""])[0]
        collection = params.get("collection", [None])[0]
        # Claude enhancement now runs by default. Pass enhance=false to skip it
        # (e.g. for a faster, free, keyword-only lookup).
        enhance = params.get("enhance", ["true"])[0].lower() == "true"

        if not query:
            self._send_json(400, {"error": "Missing required query param 'q'"})
            return

        results = search(query, collection)

        response = {
            "query": query,
            "collection": collection,
            "count": len(results),
            "results": results,
        }

        if enhance:
            claude_summary = enhance_with_claude(query, results)
            response["claude_recommendation"] = claude_summary
            if claude_summary is None:
                response["claude_recommendation_error"] = (
                    "Claude enhancement unavailable (missing API key, or the call failed)."
                )

        self._send_json(200, response)

    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)
