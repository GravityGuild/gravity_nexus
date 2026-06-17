"""TrigramSearchIndex — fast substring search over a large name list."""
from __future__ import annotations

import bisect
from collections import defaultdict


class TrigramSearchIndex:
    """Substring search index backed by trigram posting lists.

    Queries of 3+ characters use trigram intersection; shorter queries fall
    back to a bisect prefix search on the sorted name list.
    """

    def __init__(self, names: list[str]) -> None:
        sorted_pairs = sorted(zip(names, (n.lower() for n in names)), key=lambda p: p[1])
        self._names: list[str] = [p[0] for p in sorted_pairs]
        self._names_lower: list[str] = [p[1] for p in sorted_pairs]
        self._index: dict[str, list[int]] = defaultdict(list)
        for i, name_lower in enumerate(self._names_lower):
            seen: set[str] = set()
            for j in range(len(name_lower) - 2):
                trigram = name_lower[j: j + 3]
                if trigram not in seen:
                    self._index[trigram].append(i)
                    seen.add(trigram)

    def search(self, query: str, limit: int = 50) -> list[str]:
        if not query:
            return []

        query_lower = query.lower()

        # Use binary search for short queries
        if len(query_lower) < 3:
            lo = bisect.bisect_left(self._names_lower, query_lower)
            results: list[str] = []
            for i in range(lo, len(self._names_lower)):
                if not self._names_lower[i].startswith(query_lower):
                    break

                results.append(self._names[i])
                if len(results) >= limit:
                    break

            return results

        trigrams = [query_lower[i: i + 3] for i in range(len(query_lower) - 2)]
        candidates = set(self._index.get(trigrams[0], []))
        for trigram in trigrams[1:]:
            candidates &= set(self._index.get(trigram, []))

        return [
            self._names[i]
            for i in sorted(candidates)
            if query_lower in self._names_lower[i]
        ][:limit]
