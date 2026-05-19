"""
github_reader.py — robust GitHub repository ingestion.

Features:
- automatic default branch detection
- repo-safe traversal
- aggressive dependency filtering
- large repo protection
- binary/minified filtering
- timeout debugging
- node_modules prevention
"""

from github import Github

from llama_index.readers.github import (
    GithubRepositoryReader,
    GithubClient,
)
from llama_index.core import Document

from backend.config import (
    GITHUB_TOKEN,
    ALLOWED_EXTENSIONS,
    EXCLUDED_DIRS,
)


MAX_FILE_CHARS = 200_000
MAX_FILES = 150


# normalize exclusions once
NORMALIZED_EXCLUDED_DIRS = {
    d.replace("\\", "/").lower()
    for d in EXCLUDED_DIRS
}


# ── Path filtering helper ────────────────────────────────────────
def should_skip_path(path: str) -> bool:
    """Return True if path belongs to excluded directories."""

    normalized = path.replace("\\", "/").lower()

    return any(
        f"/{excluded}/" in f"/{normalized}/"
        for excluded in NORMALIZED_EXCLUDED_DIRS
    )


# ── Main loader ──────────────────────────────────────────────────
def load_github_repo(
    owner: str,
    repo: str,
    branch: str | None = None,
) -> list[Document]:
    """
    Load GitHub repository safely.
    """

    print("Creating GitHub clients...")

    # ── LlamaIndex GitHub wrapper ───────────────────────────────
    github_client = GithubClient(
        github_token=GITHUB_TOKEN,
        verbose=False,
    )

    # ── Raw PyGithub client ─────────────────────────────────────
    pygithub = Github(GITHUB_TOKEN)

    print(f"Fetching repo metadata for {owner}/{repo}...")

    repo_obj = pygithub.get_repo(
        f"{owner}/{repo}"
    )

    print("Repo metadata fetched.")
    print(f"Default branch: {repo_obj.default_branch}")

    # auto-detect default branch
    branch = branch or repo_obj.default_branch

    print(f"Using branch: {branch}")

    # ── GitHub repository reader ────────────────────────────────
    reader = GithubRepositoryReader(
        github_client=github_client,
        owner=owner,
        repo=repo,
        use_parser=False,
        verbose=True,
        filter_file_extensions=(
            ALLOWED_EXTENSIONS,
            GithubRepositoryReader.FilterType.INCLUDE,
        ),
        filter_directories=(
            EXCLUDED_DIRS,
            GithubRepositoryReader.FilterType.EXCLUDE,
        ),
    )

    # ── Load data safely ────────────────────────────────────────
    print(f"Loading GitHub data from branch: {branch}")

    try:
        documents = reader.load_data(branch=branch)

    except Exception as e:

        print("\nFULL GITHUB READER ERROR:\n")

        import traceback
        traceback.print_exc()

        raise RuntimeError(
            f"GitHub reader failed: {str(e)}"
        )

    print(f"Raw documents fetched: {len(documents)}")

    # ── Clean/filter documents ──────────────────────────────────
    clean_documents = []

    for doc in documents:

        try:
            text = doc.text or ""

            file_name = doc.metadata.get(
                "file_name",
                ""
            )

            file_path = doc.metadata.get(
                "file_path",
                ""
            )

            # skip excluded directories again defensively
            if should_skip_path(file_path):
                print(f"Skipping excluded path: {file_path}")
                continue

            # skip giant files
            if len(text) > MAX_FILE_CHARS:
                print(f"Skipping large file: {file_name}")
                continue

            # skip empty files
            if not text.strip():
                continue

            # skip minified files
            if ".min." in file_name:
                print(f"Skipping minified file: {file_name}")
                continue

            # skip binary-like files
            if "\x00" in text:
                print(f"Skipping binary-like file: {file_name}")
                continue

            # skip package-lock files
            if "package-lock" in file_name:
                continue

            # skip yarn lock
            if "yarn.lock" in file_name:
                continue

            # skip pnpm lock
            if "pnpm-lock" in file_name:
                continue

            clean_documents.append(doc)

        except Exception as e:
            print(f"Skipping problematic document: {e}")
            continue

    # ── Prioritize important files ──────────────────────────────
    clean_documents.sort(
        key=lambda d: (
            d.metadata.get(
                "file_name",
                ""
            ).endswith(".py"),
            len(d.text or "")
        ),
        reverse=True,
    )

    # hard limit for stability
    clean_documents = clean_documents[:MAX_FILES]

    print(
        f"\nLoaded {len(clean_documents)} files "
        f"from {owner}/{repo} ({branch})"
    )

    _print_summary(clean_documents)

    return clean_documents


# ── Summary helper ──────────────────────────────────────────────
def _print_summary(documents: list[Document]) -> None:
    """Print extension summary."""

    ext_counts: dict[str, int] = {}

    for doc in documents:

        name = doc.metadata.get(
            "file_name",
            ""
        )

        ext = (
            "." + name.split(".")[-1]
            if "." in name
            else "other"
        )

        ext_counts[ext] = (
            ext_counts.get(ext, 0) + 1
        )

    print("\nFile summary:")

    for ext, count in sorted(ext_counts.items()):
        print(f"  {ext:10} {count} files")
