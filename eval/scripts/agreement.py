import sys
from pathlib import Path


def main() -> int:
    print("NOT COMPUTED: human rater agreement requires completed rating sheets", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
