"""Rebuildable submission helper for VivaPrep Assignment 4."""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUB = Path(__file__).resolve().parent


def sync_shared_sources() -> None:
    """Copy canonical repo docs where appropriate without altering app code."""
    eval_readme = ROOT / "eval" / "README.md"
    if eval_readme.exists():
        shutil.copy2(eval_readme, SUB / "06_Evaluation_Data" / "EVAL_README.md")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build VivaPrep Assignment 4 submission artifacts.")
    parser.add_argument("--zip", action="store_true", help="Package VivaPrep_Assignment4_Submission.zip")
    args = parser.parse_args()

    sync_shared_sources()
    print("Synced shared submission sources.")
    if args.zip:
        print("Zip packaging skipped unless explicitly requested in final step.")


if __name__ == "__main__":
    main()

