"""
Generates item_metadata.json from items.json and spells.json.

Output format:
{
  "items": { "ITEM NAME": { "wiki_slug": "/...", "no_drop": true|false|null }, ... },
  "spells": { "SPELL NAME": { "wiki_slug": "/...", "no_drop": true|false|null }, ... }
}

no_drop defaults to null (unknown) — populate manually or via a future enrichment step.
"""

import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
GAME_DATA = ROOT / "app" / "resources" / "game_data"
OUTPUT = GAME_DATA / "item_metadata.json"


def load_and_transform(path: Path, default_no_drop=None) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {name: {"wiki_slug": slug, "no_drop": default_no_drop} for name, slug in data.items()}


def main():
    metadata = {
        "items": load_and_transform(GAME_DATA / "items.json"),
        "spells": load_and_transform(GAME_DATA / "spells.json", default_no_drop=False),
    }
    OUTPUT.write_text(json.dumps(metadata, indent=4, ensure_ascii=False), encoding="utf-8")
    item_count = len(metadata["items"])
    spell_count = len(metadata["spells"])
    print(f"Written {OUTPUT} — {item_count} items, {spell_count} spells")


if __name__ == "__main__":
    main()
