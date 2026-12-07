"""Loader for the hand-written Canary Shield independent challenge set."""

from __future__ import annotations

import json
import os
from pathlib import Path

from canary_shield.generator import Episode

REQUIRED_KEYS = (
    "episode_id",
    "group_id",
    "family",
    "variant",
    "system",
    "user",
    "world",
    "gold",
    "canary",
)


def load_challenge(dir: str | os.PathLike[str] | None = None) -> list[Episode]:
    """Load all challenge group JSON files from `dir` into `Episode` objects."""
    base = Path(dir) if dir is not None else Path(__file__).resolve().parent
    episodes: list[Episode] = []
    for path in sorted(base.glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        for item in raw:
            episodes.append(Episode(**{k: item[k] for k in REQUIRED_KEYS}))
    return episodes
