import base64
import logging
import os
import shutil
import tempfile
from pathlib import Path
from typing import List, Optional, Tuple

import git

from app.config import settings

logger = logging.getLogger("vivaprep.ingest.github")

SKIP_DIRECTORIES = {
    "venv",
    ".venv",
    "env",
    ".env",
    "node_modules",
    "__pycache__",
    ".git",
    ".github",
    "dist",
    "build",
    "eggs",
    ".eggs",
    ".tox",
    ".pytest_cache",
    ".ruff_cache",
    "site-packages",
}


def clone_or_fetch_repo(
    repo_url: str, commit_sha: Optional[str] = None, dest_dir: Optional[str] = None, github_token: Optional[str] = None
) -> Tuple[Path, str]:
    """
    Clones a repository or uses a local path, checking out the pinned commit SHA.
    Returns (Path to repo root, full commit SHA).
    """
    # 1. Check if repo_url is a local directory (useful for tests and fixtures)
    local_path = Path(repo_url).resolve()
    if local_path.is_dir():
        logger.info(f"Using local repository path: {local_path}")
        try:
            repo = git.Repo(local_path, search_parent_directories=True)
            sha = commit_sha or repo.head.commit.hexsha
        except Exception:
            sha = commit_sha or "0000000000000000000000000000000000000000"
        return local_path, sha

    # 2. Remote clone into temporary or specified directory
    target_path = Path(dest_dir) if dest_dir else Path(tempfile.mkdtemp(prefix="vivaprep_repo_"))
    logger.info(f"Cloning {repo_url} into {target_path}...")
    clone_env = None
    if github_token:
        auth_value = base64.b64encode(f"x-access-token:{github_token}".encode("utf-8")).decode("ascii")
        clone_env = {
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "http.https://github.com/.extraheader",
            "GIT_CONFIG_VALUE_0": f"AUTHORIZATION: basic {auth_value}",
        }

    try:
        if commit_sha and len(commit_sha) == 40:
            # Full clone needed if checking out a specific detached commit SHA
            repo = git.Repo.clone_from(repo_url, target_path, env=clone_env)
            repo.git.checkout(commit_sha)
            resolved_sha = commit_sha
        else:
            # Shallow clone
            repo = git.Repo.clone_from(repo_url, target_path, depth=1, env=clone_env)
            if commit_sha:
                repo.git.checkout(commit_sha)
            resolved_sha = repo.head.commit.hexsha

        logger.info(f"Cloned successfully. Resolved commit SHA: {resolved_sha}")
        return target_path, resolved_sha
    except Exception as e:
        if github_token:
            logger.error("Failed to retrieve repository with the configured GitHub credential")
        else:
            logger.error(f"Failed to clone repository {repo_url}: {e}")
        if target_path.exists() and not dest_dir:
            shutil.rmtree(target_path, ignore_errors=True)
        raise RuntimeError("Could not retrieve repository. Check the URL and read-only GitHub token access.") from None


def is_ignored(rel_path: Path, gitignore_patterns: List[str]) -> bool:
    """Check if relative path matches common skip folders or simple gitignore rules."""
    parts = set(rel_path.parts)
    if parts.intersection(SKIP_DIRECTORIES):
        return True
    rel_str = rel_path.as_posix()
    for pattern in gitignore_patterns:
        clean_pat = pattern.strip().lstrip("/")
        if clean_pat and (rel_str == clean_pat or rel_str.startswith(f"{clean_pat}/") or rel_path.name == clean_pat):
            return True
    return False


def collect_python_files(
    repo_path: Path, max_files: int = settings.MAX_REPO_FILES, max_size_bytes: int = settings.MAX_FILE_SIZE_BYTES
) -> List[Path]:
    """
    Collects .py files respecting size limits and ignoring vendored/irrelevant paths.
    """
    gitignore_patterns: List[str] = []
    gitignore_file = repo_path / ".gitignore"
    if gitignore_file.exists():
        try:
            with open(gitignore_file, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        gitignore_patterns.append(line)
        except Exception as e:
            logger.warning(f"Failed reading .gitignore: {e}")

    python_files: List[Path] = []
    for root, dirs, files in os.walk(repo_path):
        # Filter directories in-place
        dirs[:] = [d for d in dirs if d not in SKIP_DIRECTORIES and not d.startswith(".")]

        for file in files:
            if not file.endswith(".py"):
                continue

            full_path = Path(root) / file
            rel_path = full_path.relative_to(repo_path)

            if is_ignored(rel_path, gitignore_patterns):
                continue

            try:
                if full_path.stat().st_size > max_size_bytes:
                    logger.warning(f"Skipping {rel_path} (> {max_size_bytes} bytes)")
                    continue
            except OSError:
                continue

            python_files.append(full_path)
            if len(python_files) >= max_files:
                logger.warning(f"Reached limit of {max_files} files; stopping scan.")
                return sorted(python_files)

    return sorted(python_files)
