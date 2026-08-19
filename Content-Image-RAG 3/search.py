#!/usr/bin/env python3
"""
Lightweight retrieval over the Content-Image-RAG manifest (command-line use).

This is metadata-based retrieval (keyword match over name/category/tags),
not embeddings-based semantic search -- appropriate for a library of a few
hundred labeled icons and slide types. If the catalog grows into the
thousands, swap this for an embeddings + vector-store approach instead.

The same logic is also exposed as a live HTTP API via api/search.py when
this repo is deployed on Vercel.

Usage:
    python search.py "fractions"
    python search.py "number line" --collection "Video Slides Resource Bank"
"""

import argparse

from core_search import search


def main():
    parser = argparse.ArgumentParser(description="Search the image/slide RAG catalog.")
    parser.add_argument("query", help="Keyword(s) to search for")
    parser.add_argument("--collection", default=None, help="Restrict to one collection")
    args = parser.parse_args()

    results = search(args.query, args.collection)

    if not results:
        print(f"No matches for '{args.query}'.")
        return

    print(f"{len(results)} match(es) for '{args.query}':\n")
    for r in results:
        print(f"- [{r['type']}] {r['name']}  ({r['collection']})")
        if r["type"] == "icon":
            print(f"    source: {r['source_pdf']}, page {r['page']}, category: {r['category']}")
        else:
            print(f"    {r['description']}")
            for ex in r["example_sources"][:3]:
                print(f"      e.g. {ex}")
        print()


if __name__ == "__main__":
    main()
