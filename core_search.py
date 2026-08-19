"""
Core retrieval logic for the Content-Image-RAG catalog.

This module is imported by both:
  - search.py         (command-line usage)
  - api/search.py      (Vercel serverless HTTP endpoint)

Kept identical to the original search.py logic -- metadata/keyword based
retrieval, no embeddings. See README.md for details.
"""

import json
import os

# Resolve manifest/ relative to THIS file (not the caller), so this works
# whether it's invoked from the repo root (CLI) or from api/ (serverless).
MANIFEST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "manifest")


def load_catalogs():
    entries = []

    icon_path = os.path.join(MANIFEST_DIR, "icon_catalog.json")
    with open(icon_path) as f:
        data = json.load(f)
    for e in data["entries"]:
        entries.append({
            "type": "icon",
            "name": e["name"],
            "category": e["category"],
            "collection": e["collection"],
            "source_pdf": e["source_pdf"],
            "page": e["page"],
            "searchable_text": " ".join([e["name"], e["category"], e["collection"]] + e.get("tags", [])).lower(),
        })

    slide_path = os.path.join(MANIFEST_DIR, "slide_bank_catalog.json")
    with open(slide_path) as f:
        data = json.load(f)
    for s in data["slide_types"]:
        entries.append({
            "type": "slide_type",
            "name": s["name"],
            "category": "Slide type",
            "collection": "Video Slides Resource Bank",
            "source_pdf": data["source_pdf"],
            "page": None,
            "description": s["description"],
            "example_sources": s["example_sources"],
            "searchable_text": " ".join([s["name"], s["description"]] + s["example_sources"]).lower(),
        })

    return entries


def search(query, collection=None):
    entries = load_catalogs()
    query_terms = query.lower().split()
    results = []
    for e in entries:
        if collection and collection.lower() not in e["collection"].lower():
            continue
        if all(term in e["searchable_text"] for term in query_terms):
            results.append(e)
    return results
