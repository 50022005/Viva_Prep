import argparse
import sys
from typing import List, Tuple

# Import common before app modules so it selects the isolated evaluation database first.
# isort: off
from common import EVALUATION_ERRORS, ROOT, SessionLocal, ensure_project
from app.models import Project
# isort: on

REPOS = ROOT / "eval" / "repos.txt"


def parse_repositories() -> List[Tuple[str, str]]:
    if not REPOS.exists():
        raise FileNotFoundError("eval/repos.txt is missing")
    entries = []
    for line_number, line in enumerate(REPOS.read_text(encoding="utf-8").splitlines(), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) != 2 or len(parts[1]) != 40:
            raise ValueError(f"eval/repos.txt:{line_number}: expected '<git-url> <full-commit-sha>'")
        entries.append((parts[0], parts[1]))
    if not entries:
        raise ValueError("No pinned repositories are configured in eval/repos.txt")
    return entries


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest configured pinned repositories into the isolated eval DB.")
    parser.add_argument(
        "--fixture",
        action="store_true",
        help="Ingest the bundled sample repository only.",
    )
    args = parser.parse_args()
    try:
        if args.fixture:
            from common import FIXTURE_REPO

            repositories = [(str(FIXTURE_REPO), "HEAD")]
        else:
            repositories = parse_repositories()
        for repo_url, sha in repositories:
            project = ensure_project(repo_url, None if sha == "HEAD" else sha)
            db = SessionLocal()
            try:
                indexed = db.query(Project).filter(Project.id == project.id).first()
                unit_count = len(indexed.code_units) if indexed else 0
                edge_count = len(indexed.edges) if indexed else 0
            finally:
                db.close()
            print(f"Indexed {project.name}: commit={project.commit_sha}; code_units={unit_count}; edges={edge_count}")
    except EVALUATION_ERRORS as exc:
        print(f"Ingestion evaluation setup failed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
