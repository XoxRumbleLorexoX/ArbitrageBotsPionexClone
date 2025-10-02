"""Append-only ledger with hashed chain for auditability."""
from __future__ import annotations

import csv
import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator


@dataclass(slots=True)
class LedgerEntry:
    """Represents a trade or event to be stored in the ledger."""

    reference: str
    event_type: str
    quantity: float
    price: float
    metadata: dict[str, str]
    previous_hash: str = field(default="")

    def compute_hash(self) -> str:
        payload = f"{self.reference}{self.event_type}{self.quantity}{self.price}{sorted(self.metadata.items())}{self.previous_hash}".encode()
        return hashlib.sha256(payload).hexdigest()


class Ledger:
    """Simple append-only ledger that stores entries and supports CSV export."""

    def __init__(self) -> None:
        self._entries: list[LedgerEntry] = []

    def append(self, entry: LedgerEntry) -> str:
        """Append a new entry to the ledger after chaining hashes."""
        previous_hash = self._entries[-1].compute_hash() if self._entries else "GENESIS"
        entry.previous_hash = previous_hash
        digest = entry.compute_hash()
        self._entries.append(entry)
        return digest

    def export_csv(self, path: Path) -> None:
        """Export entries to CSV for HMRC CGT reporting workflows."""
        fieldnames = ["reference", "event_type", "quantity", "price", "metadata", "previous_hash"]
        with path.open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            for entry in self._entries:
                writer.writerow(
                    {
                        "reference": entry.reference,
                        "event_type": entry.event_type,
                        "quantity": entry.quantity,
                        "price": entry.price,
                        "metadata": entry.metadata,
                        "previous_hash": entry.previous_hash,
                    }
                )

    def __iter__(self) -> Iterator[LedgerEntry]:
        return iter(self._entries)

    def lots_fifo(self) -> Iterable[LedgerEntry]:  # pragma: no cover - placeholder
        """Placeholder for FIFO lot tracking."""
        return list(self._entries)

    def lots_lifo(self) -> Iterable[LedgerEntry]:  # pragma: no cover - placeholder
        """Placeholder for LIFO lot tracking."""
        return list(reversed(self._entries))
