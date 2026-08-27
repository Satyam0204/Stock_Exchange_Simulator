"""Publish generated JSONL stock events to Google Cloud Pub/Sub.

Authentication uses Google Application Default Credentials. No credentials
are stored in this project.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any, Iterator
from dotenv import load_dotenv

DEFAULT_INPUT = Path(__file__).resolve().parent / "events.jsonl"
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_FILE)

def read_events(input_path: Path, limit: int | None = None) -> Iterator[dict[str, Any]]:
    """Read one JSON event per line and reject malformed input early."""
    with input_path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"Invalid JSON on line {line_number} of {input_path}"
                ) from error
            if not isinstance(event, dict):
                raise ValueError(f"Event on line {line_number} must be a JSON object")
            yield event
            if limit is not None and line_number >= limit:
                return


def publish_events(
    input_path: Path,
    project_id: str,
    topic_id: str,
    limit: int | None = None,
    dry_run: bool = False,
) -> int:
    events = read_events(input_path, limit=limit)
    if dry_run:
        count = 0
        for event in events:
            print(json.dumps(event, separators=(",", ":")))
            count += 1
        return count

    try:
        from google.cloud import pubsub_v1
    except ImportError as error:
        raise RuntimeError(
            "Install the Pub/Sub client first: "
            "pip install google-cloud-pubsub"
        ) from error

    publisher = pubsub_v1.PublisherClient()
    topic_path = publisher.topic_path(project_id, topic_id)
    count = 0
    for event in events:
        payload = json.dumps(event, separators=(",", ":")).encode("utf-8")
        publisher.publish(topic_path, payload).result()
        count += 1
    return count


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--project-id", default=os.getenv("GCP_PROJECT_ID"))
    parser.add_argument("--topic-id", default=os.getenv("PUBSUB_TOPIC_ID"))
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and print events without importing or contacting Pub/Sub",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.input.exists():
        raise SystemExit(
            f"Input file not found: {args.input}. Generate events first."
        )
    if args.limit is not None and args.limit < 1:
        raise SystemExit("--limit must be at least 1")
    if not args.dry_run and (not args.project_id or not args.topic_id):
        raise SystemExit(
            "Provide --project-id and --topic-id, or set GCP_PROJECT_ID "
            "and PUBSUB_TOPIC_ID."
        )

    count = publish_events(
        input_path=args.input,
        project_id=args.project_id or "dry-run",
        topic_id=args.topic_id or "dry-run",
        limit=args.limit,
        dry_run=args.dry_run,
    )
    action = "Validated" if args.dry_run else "Published"
    print(f"{action} {count:,} events")


if __name__ == "__main__":
    main()
