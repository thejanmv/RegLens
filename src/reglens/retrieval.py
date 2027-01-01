from collections.abc import Callable, Sequence
from typing import Protocol

from reglens.models import AccessLevel, Chunk

RRF_K = 60


class SearchStore(Protocol):
    def search_vector(
        self, vector: Sequence[float], access: Sequence[AccessLevel], limit: int
    ) -> list[Chunk]: ...
    def search_text(self, query: str, access: Sequence[AccessLevel], limit: int) -> list[Chunk]: ...


def fuse(*rankings: Sequence[Chunk]) -> list[Chunk]:
    """Reciprocal rank fusion: combines rankings whose raw scores are not comparable."""
    scores: dict[str, float] = {}
    by_id: dict[str, Chunk] = {}
    for ranking in rankings:
        for rank, chunk in enumerate(ranking, 1):
            scores[chunk.id] = scores.get(chunk.id, 0.0) + 1 / (RRF_K + rank)
            by_id[chunk.id] = chunk
    return [by_id[i] for i in sorted(scores, key=lambda i: (-scores[i], i))]


class Retriever:
    def __init__(
        self,
        store: SearchStore,
        embed: Callable[[str], list[float]],
        rerank: Callable[[str, Sequence[str]], list[float]],
    ) -> None:
        self._store, self._embed, self._rerank = store, embed, rerank

    def baseline(self, query: str, access: Sequence[AccessLevel], k: int = 5) -> list[Chunk]:
        """Vector search only. The evals compare the full pipeline against this."""
        return self._store.search_vector(self._embed(query), access, k)

    def retrieve(
        self, query: str, access: Sequence[AccessLevel], k: int = 5, pool: int = 20
    ) -> list[Chunk]:
        merged = fuse(
            self._store.search_vector(self._embed(query), access, pool),
            self._store.search_text(query, access, pool),
        )[:pool]
        if not merged:
            return []
        scores = self._rerank(query, [f"{c.doc_title} {c.heading}\n{c.content}" for c in merged])
        order = sorted(range(len(merged)), key=lambda i: -scores[i])
        return [merged[i] for i in order[:k]]
