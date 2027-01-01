"""Small open models run in-process on CPU: no extra account, no per-call cost."""

from collections.abc import Sequence
from functools import lru_cache

from fastembed import TextEmbedding
from fastembed.rerank.cross_encoder import TextCrossEncoder

from reglens.config import get_settings


@lru_cache
def _embedder() -> TextEmbedding:
    return TextEmbedding(get_settings().embed_model)


@lru_cache
def _reranker() -> TextCrossEncoder:
    return TextCrossEncoder(get_settings().rerank_model)


def embed_passages(texts: Sequence[str]) -> list[list[float]]:
    return [v.tolist() for v in _embedder().passage_embed(list(texts))]


def embed_query(text: str) -> list[float]:
    vector: list[float] = next(iter(_embedder().query_embed(text))).tolist()
    return vector


def rerank_scores(query: str, texts: Sequence[str]) -> list[float]:
    return [float(s) for s in _reranker().rerank(query, list(texts))]


def warm_up() -> None:
    """Load both models now rather than during someone's first question."""
    embed_query("warm up")
    rerank_scores("warm up", ["warm up"])
