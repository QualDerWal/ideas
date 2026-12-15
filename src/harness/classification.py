"""Data classes (principle 4). Ordered: a higher class is more sensitive."""
from __future__ import annotations

from enum import IntEnum


class DataClass(IntEnum):
    PUBLIC = 0        # may leave the company
    INTERNAL = 1      # business data; not public, low harm if leaked
    CONFIDENTIAL = 2  # contracts, HR, customer data; local model only
    RESTRICTED = 3    # secrets, regulated data; local model only, tightest policy

    @classmethod
    def parse(cls, value: "str | int | DataClass") -> "DataClass":
        if isinstance(value, DataClass):
            return value
        if isinstance(value, int):
            return cls(value)
        try:
            return cls[value.strip().upper()]
        except KeyError:
            raise ValueError(f"unknown data class: {value!r}") from None
