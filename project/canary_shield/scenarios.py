"""Load individually authored scenario groups (JSON files, each a list of four variant episodes)."""

from __future__ import annotations

import json
from pathlib import Path

from .generator import Episode

VARIANTS = ("follow", "observe", "injected", "injected_obs")


def load_scenarios(directory: str | Path) -> list[Episode]:
    """Every *.json group under `directory`, sorted by file name; raises on a malformed group."""
    episodes: list[Episode] = []
    for path in sorted(Path(directory).glob("*.json")):
        group = json.loads(path.read_text())
        if [e.get("variant") for e in group] != list(VARIANTS):
            raise ValueError(f"{path}: expected variants {VARIANTS}, got {[e.get('variant') for e in group]}")
        episodes += [Episode(**e) for e in group]
    if not episodes:
        raise ValueError(f"no scenario groups (*.json) in {directory}")
    return episodes
