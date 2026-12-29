"""Evaluate the Customer Support Ticket Classifier on data/golden_data.jsonl.

Usage:
    uv run python scripts/evaluate.py        # runs all golden tickets
    uv run python scripts/evaluate.py 10     # runs the first 10 tickets
"""

import json
import sys
from pathlib import Path

from ticket_classifier.pipeline import app as ticket_chain

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "golden_data.jsonl"


def main() -> None:
    with DATA_PATH.open(encoding="utf-8") as file:
        rows = [json.loads(line) for line in file if line.strip()]

    limit = int(sys.argv[1]) if len(sys.argv) > 1 else len(rows)
    rows = rows[:limit]

    totals = {"category": 0, "priority": 0, "routing_queue": 0, "exact_match": 0}
    mismatches = []

    for idx, row in enumerate(rows, 1):
        result = ticket_chain.invoke(
            {
                "ticket_id": row["ticket_id"],
                "channel": row["channel"],
                "ticket_text": row["ticket_text"],
            },
            config={"metadata": {"langfuse_tags": ["evaluate", row["kind"]]}},
        )

        cat_ok = result["category"] == row["category"]
        pri_ok = result["priority"] == row["priority"]
        queue_ok = result["routing_queue"] == row["routing_queue"]
        exact_ok = cat_ok and pri_ok and queue_ok

        totals["category"] += int(cat_ok)
        totals["priority"] += int(pri_ok)
        totals["routing_queue"] += int(queue_ok)
        totals["exact_match"] += int(exact_ok)

        status = "PASS" if exact_ok else "DIFF"
        print(
            f"[{idx:02d}/{len(rows):02d}] {status} | {row['ticket_id']} "
            f"| got=({result['category']}, {result['priority']}) "
            f"| want=({row['category']}, {row['priority']})"
        )
        if not exact_ok:
            mismatches.append((row, result))

    n = len(rows) or 1
    print("\n--- Evaluation Summary ---")
    for metric, score in totals.items():
        print(f"{metric:15}: {score}/{n} ({score / n * 100:.1f}%)")

    if mismatches:
        print(f"\nMismatches ({len(mismatches)}):")
        for row, got in mismatches:
            print(f"  - {row['ticket_id']} ({row['kind']}): {row['ticket_text']}")
            print(f"    want: {row['category']} / {row['priority']} / {row['routing_queue']}")
            print(f"    got : {got['category']} / {got['priority']} / {got['routing_queue']}")


if __name__ == "__main__":
    main()
