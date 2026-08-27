"""Generate simulated stock events for local streaming tests.

The events are derived from prepared historical NIFTY rows. They are simulated
market events, not live market data.
"""

from __future__ import annotations

import argparse
import json
import random
import uuid
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_INPUT = PROJECT_DIR / "Sources" / "source_data" / "historical" / "2025.csv"
DEFAULT_OUTPUT = PROJECT_DIR / "Sources" / "streaming" / "events.jsonl"
REQUIRED_COLUMNS = {"Date", "Ticker", "Open", "High", "Low", "Close", "Volume"}


def _as_float(value: Any, fallback: float = 0.0) -> float:
    number = pd.to_numeric(value, errors="coerce")
    return fallback if pd.isna(number) else float(number)


def _as_int(value: Any, fallback: int = 0) -> int:
    number = pd.to_numeric(value, errors="coerce")
    return fallback if pd.isna(number) else max(0, int(number))


def load_source(input_path: Path) -> pd.DataFrame:
    """Load and lightly validate the historical rows used as event seeds."""
    frame = pd.read_csv(input_path)
    missing = REQUIRED_COLUMNS.difference(frame.columns)
    if missing:
        missing_columns = ", ".join(sorted(missing))
        raise ValueError(f"Input is missing required columns: {missing_columns}")

    frame = frame.dropna(subset=["Ticker", "Date"]).copy()
    if frame.empty:
        raise ValueError("Input contains no usable rows")
    return frame


def _event_time(source_date: Any, sequence_number: int) -> datetime:
    parsed = pd.to_datetime(source_date, utc=True, errors="coerce")
    if pd.isna(parsed):
        raise ValueError(f"Invalid source date: {source_date!r}")
    trading_day = parsed.to_pydatetime().date()
    market_open = datetime.combine(
        trading_day,
        time(hour=9, minute=15),
        tzinfo=timezone.utc,
    )
    return market_open + timedelta(seconds=sequence_number)


def _normal_event(row: pd.Series, sequence_number: int, rng: random.Random) -> dict[str, Any]:
    low = _as_float(row["Low"])
    high = _as_float(row["High"], fallback=low)
    if high < low:
        low, high = high, low
    price = low if high == low else rng.uniform(low, high)

    return {
        "event_id": str(uuid.UUID(int=rng.getrandbits(128))),
        "symbol": str(row["Ticker"]),
        "event_time": _event_time(row["Date"], sequence_number).isoformat(),
        "price": round(price, 2),
        "volume": _as_int(row["Volume"]),
        "exchange": "NSE",
    }


def generate_events(
    frame: pd.DataFrame,
    count: int = 20,
    seed: int = 42,
    duplicate_rate: float = 0.10,
    late_rate: float = 0.10,
    invalid_rate: float = 0.10,
) -> Iterator[dict[str, Any]]:
    """Yield deterministic simulated events, including intentional bad records."""
    if count < 1:
        raise ValueError("count must be at least 1")
    for rate_name, rate in (
        ("duplicate_rate", duplicate_rate),
        ("late_rate", late_rate),
        ("invalid_rate", invalid_rate),
    ):
        if not 0 <= rate <= 1:
            raise ValueError(f"{rate_name} must be between 0 and 1")

    rng = random.Random(seed)
    previous_event: dict[str, Any] | None = None
    for sequence_number in range(count):
        row = frame.iloc[sequence_number % len(frame)]
        event = _normal_event(row, sequence_number, rng)
        event_type = rng.random()

        if previous_event is not None and event_type < duplicate_rate:
            event = previous_event.copy()
        elif event_type < duplicate_rate + late_rate and sequence_number > 0:
            event["event_time"] = _event_time(
                row["Date"], max(0, sequence_number - 2)
            ).isoformat()
        elif event_type < duplicate_rate + late_rate + invalid_rate:
            if sequence_number % 2:
                event["price"] = -abs(event["price"] or 1.0)
            else:
                event["symbol"] = None

        previous_event = event
        yield event


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--duplicate-rate", type=float, default=0.10)
    parser.add_argument("--late-rate", type=float, default=0.10)
    parser.add_argument("--invalid-rate", type=float, default=0.10)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    events = generate_events(
        load_source(args.input),
        count=args.count,
        seed=args.seed,
        duplicate_rate=args.duplicate_rate,
        late_rate=args.late_rate,
        invalid_rate=args.invalid_rate,
    )

    output = args.output
    if output is None:
        for event in events:
            print(json.dumps(event, separators=(",", ":")))
        return

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as stream:
        for event in events:
            stream.write(json.dumps(event, separators=(",", ":")))
            stream.write("\n")
    print(f"Wrote {args.count:,} events to {output}")


if __name__ == "__main__":
    main()
