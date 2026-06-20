"""Loads bundled EverQuest game data (items and spells) for use in log parsing."""
from __future__ import annotations

import json
from pathlib import Path


def _data_dir() -> Path:
    # In development:  app/services/ → app/ → app/resources/game_data/
    # In Nuitka build: game_data/ is included next to the app module root
    dev_path = Path(__file__).resolve().parent.parent / "resources" / "game_data"
    if dev_path.exists():
        return dev_path
    return Path(__file__).resolve().parent.parent / "game_data"


def get_game_data_file(filename: str) -> Path:
    """Return the absolute Path to *filename* inside the game data directory."""
    return _data_dir() / filename


def load_item_names() -> list[str]:
    """Return canonical item names from item_metadata.json (uppercase keys)."""
    path = _data_dir() / "item_metadata.json"
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return list(json.load(f).get("items", {}).keys())


def load_item_data() -> dict[str, str]:
    """Return all item and spell data from the bundled game data.

    Returns a dict mapping canonical item name (uppercase, as stored in the
    JSON) to its wiki slug (e.g. ``"/Arctic_Wyvern_Tunic"``).  Both items.json
    and spells.json are merged; spells from the latter take precedence on
    collision.
    """
    data_dir = _data_dir()
    data: dict[str, str] = {}
    for filename in ("items.json", "spells.json"):
        path = data_dir / filename
        if not path.exists():
            continue
        with open(path, encoding="utf-8") as f:
            data.update(json.load(f))
    return data
