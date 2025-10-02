"""Backfill OHLCV data from local CSV files."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Backfill OHLCV data from CSV")
    parser.add_argument("source", type=Path, help="Path to the OHLCV CSV file")
    parser.add_argument("symbol", help="Trading symbol")
    return parser.parse_args()


def load_csv(path: Path) -> pd.DataFrame:
    """Load a CSV with expected OHLCV columns."""
    df = pd.read_csv(path)
    required = {"timestamp", "open", "high", "low", "close", "volume"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    return df


def main() -> None:
    args = parse_args()
    data = load_csv(args.source)
    print(f"Loaded {len(data)} rows for {args.symbol}")


if __name__ == "__main__":
    main()
