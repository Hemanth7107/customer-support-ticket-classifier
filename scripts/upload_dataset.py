"""Upload a stratified sample of data/golden_data.jsonl to a Langfuse dataset.

Usage:
    uv run python scripts/upload_dataset.py
"""

import json
import random
from pathlib import Path

from langfuse import get_client

# Load .env before initializing Langfuse client
import ticket_classifier.config  # noqa: F401

DATASET = "ticketclassifier-golden-10"
SIZE = 10
GROUP_BY = "category"
DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "golden_data.jsonl"


def stratified_sample(rows: list[dict], size: int) -> list[tuple[int, dict]]:
    groups: dict[str, list[tuple[int, dict]]] = {}
    for number, row in enumerate(rows, 1):
        groups.setdefault(row[GROUP_BY], []).append((number, row))

    shares = {name: size * len(group) / len(rows) for name, group in groups.items()}
    counts = {name: int(share) for name, share in shares.items()}

    by_fraction = sorted(shares, key=lambda name: shares[name] - counts[name], reverse=True)
    for name in by_fraction[: size - sum(counts.values())]:
        counts[name] += 1

    picker = random.Random(42)
    return [item for name, group in groups.items() for item in picker.sample(group, counts[name])]


def upload_sample() -> None:
    with DATA_PATH.open(encoding="utf-8") as file:
        rows = [json.loads(line) for line in file if line.strip()]

    sample = stratified_sample(rows, min(SIZE, len(rows)))

    langfuse = get_client()
    langfuse.create_dataset(
        name=DATASET,
        description="Stratified sample of Customer Support Ticket Classifier golden data",
    )

    for number, row in sample:
        langfuse.create_dataset_item(
            dataset_name=DATASET,
            id=f"{DATASET}-line-{number}",
            input={"ticket_text": row["ticket_text"]},
            expected_output={
                "category": row["category"],
                "priority": row["priority"],
                "routing_queue": row["routing_queue"],
                "clarity": row["clarity"],
            },
            metadata={
                "ticket_id": row["ticket_id"],
                "channel": row["channel"],
                "kind": row["kind"],
                "source": row["source"],
            },
        )
        print(f"{row['category']:10} | {row['priority']:6} | {row['ticket_text'][:60]}")

    langfuse.flush()
    print(f"\nUploaded {len(sample)} tickets to Langfuse dataset '{DATASET}'")


if __name__ == "__main__":
    upload_sample()
