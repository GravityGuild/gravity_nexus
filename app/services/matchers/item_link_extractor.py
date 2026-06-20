"""ItemLinkExtractor — finds item names from the known item list in log messages.

In Project 1999 EverQuest, linked items appear as plain text in the log.
This extractor uses an Aho-Corasick automaton built from the known item names
so each message scan is O(message_length) regardless of list size.
"""
from __future__ import annotations

from typing import Optional

import ahocorasick


def _apostrophe_variants(name: str) -> list[str]:
    """Return all apostrophe/backtick spelling variants of *name*.

    Mirrors fixApostrophes() in resources/game_data/consolidatedItems.ts.
    EQ item names use backticks in some log versions and apostrophes in others.
    """
    if "`" in name:
        return [name, name.replace("`", ""), name.replace("`", "'")]
    if "'" in name:
        return [name, name.replace("'", ""), name.replace("'", "`")]
    return [name]


class ItemLinkExtractor:
    """Multi-pattern item name matcher backed by an Aho-Corasick automaton.

    Call :meth:`update_known_items` with a ``{name: slug}`` dict to load item
    data.  Until then, :meth:`extract` returns an empty dict without error.
    """

    def __init__(self) -> None:
        self._automaton: Optional[ahocorasick.Automaton] = None

    def update_known_items(self, items: dict[str, str]) -> None:
        """Rebuild the automaton from *items* (``{canonical_name: slug}``).

        Keys are stored lowercase for case-insensitive matching.  Apostrophe
        and backtick variants are added automatically so all EQ log spellings
        are recognised.  Must be called on the main thread.
        """
        A: ahocorasick.Automaton = ahocorasick.Automaton()
        for canonical, slug in items.items():
            for variant in _apostrophe_variants(canonical):
                A.add_word(variant.lower(), (canonical, slug))
        A.make_automaton()
        self._automaton = A

    def extract(self, message: str) -> dict[str, str]:
        """Return items found in *message* as ``{canonical_name: slug}``.

        Matching is case-insensitive.  O(len(message)) once the automaton is
        built.  Returns an empty dict before :meth:`update_known_items` is called.
        """
        if self._automaton is None:
            return {}
        return {name: slug for _, (name, slug) in self._automaton.iter(message.lower())}
