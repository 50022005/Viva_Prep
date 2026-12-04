#!/usr/bin/env python3
"""Fetch the live API's generated OpenAPI document into docs/openapi.json."""

import argparse
import json
from pathlib import Path
from urllib.request import urlopen


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("base_url", nargs="?", default="http://localhost:8000")
    args = parser.parse_args()
    with urlopen(args.base_url.rstrip("/") + "/openapi.json", timeout=15) as response:
        spec = json.loads(response.read().decode("utf-8"))
    output = Path(__file__).resolve().parents[1] / "docs" / "openapi.json"
    output.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
