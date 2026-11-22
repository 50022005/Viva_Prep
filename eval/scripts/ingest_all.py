import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPOS = ROOT / "eval" / "repos.txt"


def main() -> int:
    if not REPOS.exists():
        print("NOT COMPUTED: eval/repos.txt is missing", file=sys.stderr)
        return 2

    entries = [
        line.strip()
        for line in REPOS.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    if not entries:
        print("NOT COMPUTED: no pinned repositories are configured", file=sys.stderr)
        return 2

    invalid = [entry for entry in entries if len(entry.split()) != 2]
    if invalid:
        print("NOT COMPUTED: each repos.txt line must be '<git-url> <pinned-commit-sha>'", file=sys.stderr)
        return 2

    print("Repository list is pinned but ingestion execution is not implemented.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
