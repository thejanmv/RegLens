"""Measure search on the golden set: vector-only baseline against the full pipeline.

Needs the loaded database, but no model key and no cost.
"""

import os
import time
from collections.abc import Callable
from datetime import date
from pathlib import Path

import yaml

from reglens import embeddings
from reglens.config import get_settings
from reglens.models import AccessLevel, Chunk
from reglens.retrieval import Retriever
from reglens.store import Store

ROOT = Path(__file__).parents[1]
K = 5
ACCESS: dict[str, list[AccessLevel]] = {"public": ["public"], "internal": ["public", "internal"]}


def main() -> None:
    questions = yaml.safe_load((ROOT / "evals/golden.yaml").read_text())["questions"]
    store = Store(get_settings().database_url.get_secret_value())
    retriever = Retriever(store, embeddings.embed_query, embeddings.rerank_scores)
    retriever.retrieve("warm up the models", ["public"])
    systems: dict[str, Callable[..., list[Chunk]]] = {
        "Vector only (baseline)": retriever.baseline,
        "Hybrid + rerank": retriever.retrieve,
    }
    rows, details, leaks = [], [], 0
    for name, search in systems.items():
        ranks: list[int | None] = []
        times = []
        for q in questions:
            started = time.perf_counter()
            found = search(q["question"], ACCESS[q["access"]], k=K)
            times.append((time.perf_counter() - started) * 1000)
            if q["access"] == "public":
                leaks += sum(c.access_level != "public" for c in found)
            if not q["expect"]:
                continue
            wanted = {(e["doc"], e["clause"]) for e in q["expect"]}
            rank = next((i for i, c in enumerate(found, 1) if (c.doc_id, c.clause) in wanted), None)
            ranks.append(rank)
            if rank is None:
                got = ", ".join(f"{c.doc_id} {c.clause}" for c in found)
                details.append(f"- {name}: `{q['id']}` {q['question']} Got: {got}")
        n = len(ranks)
        hits = sum(r is not None for r in ranks)
        first = sum(r == 1 for r in ranks)
        mrr = sum(1 / r for r in ranks if r) / n
        p95 = sorted(times)[int(len(times) * 0.95) - 1]
        rows.append(
            f"| {name} | {hits}/{n} ({hits / n:.0%}) | {first}/{n} ({first / n:.0%})"
            f" | {mrr:.2f} | {p95:.0f} ms |"
        )
    store.close()
    report = "\n".join(
        [
            "# Retrieval results",
            "",
            f"Run {date.today()} on a laptop ({os.uname().machine}), {n} answerable questions.",
            "",
            f"| Search | Right clause in top {K} | Right clause first | MRR | p95 search time |",
            "|---|---|---|---|---|",
            *rows,
            "",
            f"Internal passages returned to a public caller: {leaks}.",
            "",
            "## Misses",
            "",
            *(details or ["None."]),
            "",
        ]
    )
    (ROOT / "evals/results/retrieval.md").write_text(report)
    print(report)


if __name__ == "__main__":
    main()
