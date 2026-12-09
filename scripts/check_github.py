"""Read-only integration check for GitHub source ingestion. Executes no repo code."""
import argparse
import asyncio
import json

from backend.config import Settings
from backend.contracts import RunInput
from backend.repository import github_index


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("repository", help="GitHub owner/repository")
    parser.add_argument("--branch", default="main")
    args = parser.parse_args()
    request = RunInput(source="github", repository=args.repository, branch=args.branch,
                       title="Read-only ingestion check", description="Verify that public repository source can be indexed.",
                       expected="Source is pinned to a commit and indexed without execution.")
    index = await github_index(request.repository, request.branch, Settings())
    print(json.dumps({"repository": index["repository"], "commit": index["revision"],
                      "files_indexed": len(index["files"]), "total_tree_files": index["total_tree_files"],
                      "partial": index["truncated"], "test_files_found": len(index["test_files"]),
                      "execution": index["execution"]}, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
