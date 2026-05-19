"""
scripts/ingest.py — CLI script to run ingestion without starting the server.

Use this to pre-build the index before opening the chat UI.

Usage:
    python scripts/ingest.py
    python scripts/ingest.py --owner karpathy --repo minGPT --branch master
"""

import argparse
import sys
from pathlib import Path

# make sure backend/ is importable when running from project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.ingestion.pipeline import run_ingestion
from backend.config import DEFAULT_REPO_OWNER, DEFAULT_REPO_NAME, DEFAULT_BRANCH


def main():
    parser = argparse.ArgumentParser(description="Ingest a GitHub repo into ChromaDB")
    parser.add_argument("--owner",  default=DEFAULT_REPO_OWNER, help="GitHub username or org")
    parser.add_argument("--repo",   default=DEFAULT_REPO_NAME,  help="Repository name")
    parser.add_argument("--branch", default=DEFAULT_BRANCH,     help="Branch to index")
    args = parser.parse_args()

    if not args.owner or not args.repo:
        print("Error: --owner and --repo are required.")
        print("Set DEFAULT_REPO_OWNER and DEFAULT_REPO_NAME in .env, or pass them as arguments.")
        sys.exit(1)

    index, nodes = run_ingestion(
        owner=args.owner,
        repo=args.repo,
        branch=args.branch,
    )

    print(f"\nDone. {len(nodes)} nodes stored in ChromaDB.")
    print("You can now start the server: uvicorn backend.api.main:app --reload")


if __name__ == "__main__":
    main()