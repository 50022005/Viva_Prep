#!/usr/bin/env python3
"""Small public-deployment smoke test; never prints credentials."""

import argparse
import json
import sys
import urllib.error
import urllib.request


def get_json(url: str) -> tuple[int, dict]:
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            body = response.read(1_000_000).decode("utf-8", errors="replace")
            try:
                payload = json.loads(body)
            except json.JSONDecodeError:
                payload = {"body": body[:500]}
            return response.status, payload
    except urllib.error.HTTPError as exc:
        return exc.code, {"error": f"HTTP {exc.code}"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("base_url", help="Backend base URL, for example https://api.example.com")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    healthy, body = get_json(f"{base}/health")
    print(f"{'PASS' if healthy == 200 and body.get('status') == 'ok' else 'FAIL'} health: HTTP {healthy}")
    spec_status, spec = get_json(f"{base}/openapi.json")
    paths = spec.get("paths", {}) if spec_status == 200 else {}
    auth_ready = any(path in paths for path in ("/auth/register", "/users", "/auth/signup"))
    if not auth_ready:
        print("BLOCKED user creation: no public registration endpoint is implemented")
        print("BLOCKED repository ingestion and viva session: authentication prerequisite is missing")
        return 1
    print("BLOCKED authenticated smoke flow: configure a disposable account and fixture repository before running")
    return 1


if __name__ == "__main__":
    sys.exit(main())
