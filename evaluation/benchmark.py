"""Benchmark CLI. Phase 0: validates the dataset only and produces NO results."""

import json
import sys
from pathlib import Path

DATASET = Path(__file__).parent / "datasets" / "sample_queries.json"


def main() -> int:
    data = json.loads(DATASET.read_text(encoding="utf-8"))
    ids = [item["id"] for item in data["items"]]
    if len(ids) != len(set(ids)):
        print("Dataset error: duplicate ids.")
        return 1
    print(f"Dataset OK: {len(ids)} fixture items ({data['provenance']}).")
    print("Benchmark execution is not implemented (Phase 6). No results were generated.")
    return 2


if __name__ == "__main__":
    sys.exit(main())
