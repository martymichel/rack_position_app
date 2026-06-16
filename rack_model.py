"""Datenmodell fuer die Rack-Position Qualifizierungs-App."""

import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


# Konstanten
COLS = 15
ROWS_LOWER = 7
ROWS_UPPER = 7
ROWS_TOTAL = ROWS_UPPER + ROWS_LOWER
NUM_POSITIONS = COLS * ROWS_LOWER  # 105


class PositionState(Enum):
    EMPTY = "leer"
    GOOD = "gut"
    BAD = "schlecht"


@dataclass
class RackPattern:
    rack_id: str
    name: str
    positions: list  # list[PositionState], Laenge 105
    created: str = ""
    description: str = ""

    def __post_init__(self):
        if not self.created:
            self.created = datetime.now().isoformat(timespec="seconds")
        if len(self.positions) != NUM_POSITIONS:
            raise ValueError(f"Erwartet {NUM_POSITIONS} Positionen, erhalten {len(self.positions)}")

    def count_by_state(self) -> dict:
        counts = {s: 0 for s in PositionState}
        for p in self.positions:
            counts[p] += 1
        return counts

    def to_dict(self) -> dict:
        return {
            "rack_id": self.rack_id,
            "name": self.name,
            "description": self.description,
            "created": self.created,
            "positions": [p.value for p in self.positions],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "RackPattern":
        state_map = {s.value: s for s in PositionState}
        positions = [state_map[v] for v in d["positions"]]
        return cls(
            rack_id=d["rack_id"],
            name=d["name"],
            positions=positions,
            created=d.get("created", ""),
            description=d.get("description", ""),
        )

    def copy_with_id(self, new_id: str) -> "RackPattern":
        return RackPattern(
            rack_id=new_id,
            name=self.name,
            positions=list(self.positions),
            created=datetime.now().isoformat(timespec="seconds"),
            description=self.description,
        )


@dataclass
class ComparisonResult:
    match_count: int = 0
    mismatch_count: int = 0
    match_rate: float = 0.0
    false_positives: list = field(default_factory=list)   # Pos-Nummern: erwartet BAD, erkannt GOOD
    false_negatives: list = field(default_factory=list)    # Pos-Nummern: erwartet GOOD, erkannt BAD
    mismatches: list = field(default_factory=list)         # Alle abweichenden Pos-Nummern
    details: list = field(default_factory=list)            # (pos_num, expected, recognized) Tupel


def compare(expected: RackPattern, recognized: RackPattern) -> ComparisonResult:
    result = ComparisonResult()
    for i in range(NUM_POSITIONS):
        pos_num = i + 1
        exp = expected.positions[i]
        rec = recognized.positions[i]
        if exp == rec:
            result.match_count += 1
        else:
            result.mismatch_count += 1
            result.mismatches.append(pos_num)
            result.details.append((pos_num, exp, rec))
            if exp == PositionState.BAD and rec == PositionState.GOOD:
                result.false_positives.append(pos_num)
            elif exp == PositionState.GOOD and rec == PositionState.BAD:
                result.false_negatives.append(pos_num)
    total = result.match_count + result.mismatch_count
    result.match_rate = (result.match_count / total * 100) if total > 0 else 0.0
    return result


class RackManager:
    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        self.racks: dict = {}  # rack_id -> RackPattern
        self._next_number: int = 1

    @property
    def json_path(self) -> str:
        return os.path.join(self.data_dir, "dummy_racks.json")

    def load(self) -> None:
        if not os.path.exists(self.json_path):
            return
        with open(self.json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self._next_number = data.get("next_number", 1)
        for rd in data.get("racks", []):
            pattern = RackPattern.from_dict(rd)
            self.racks[pattern.rack_id] = pattern

    def save(self) -> None:
        os.makedirs(self.data_dir, exist_ok=True)
        data = {
            "version": 1,
            "next_number": self._next_number,
            "racks": [r.to_dict() for r in self.racks.values()],
        }
        with open(self.json_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def next_id(self) -> str:
        rid = f"DUMMY-{self._next_number:03d}"
        self._next_number += 1
        return rid

    def add_rack(self, pattern: RackPattern) -> str:
        self.racks[pattern.rack_id] = pattern
        self.save()
        return pattern.rack_id

    def update_rack(self, pattern: RackPattern) -> None:
        self.racks[pattern.rack_id] = pattern
        self.save()

    def remove_rack(self, rack_id: str) -> None:
        self.racks.pop(rack_id, None)
        self.save()

    def get_rack(self, rack_id: str) -> Optional[RackPattern]:
        return self.racks.get(rack_id)

    def list_racks(self) -> list:
        return sorted(self.racks.values(), key=lambda r: r.rack_id)

    # --- Preset-Generatoren ---

    @staticmethod
    def create_empty() -> list:
        return [PositionState.EMPTY] * NUM_POSITIONS

    @staticmethod
    def create_all_good() -> list:
        return [PositionState.GOOD] * NUM_POSITIONS

    @staticmethod
    def create_all_bad() -> list:
        return [PositionState.BAD] * NUM_POSITIONS

    @staticmethod
    def create_mixed() -> list:
        """Schachbrett-Muster: abwechselnd gut/schlecht."""
        positions = []
        for i in range(NUM_POSITIONS):
            row = i // COLS
            col = i % COLS
            if (row + col) % 2 == 0:
                positions.append(PositionState.GOOD)
            else:
                positions.append(PositionState.BAD)
        return positions


def pos_to_grid(pos_num: int) -> tuple:
    """Position (1-105) -> (col, row), row 0 = untere Reihe."""
    idx = pos_num - 1
    row = idx // COLS
    col = idx % COLS
    return (col, row)


def grid_to_pos(col: int, row: int) -> int:
    """(col, row) -> Position (1-105), row 0 = untere Reihe."""
    return row * COLS + col + 1
