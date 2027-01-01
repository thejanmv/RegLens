"""Real Postgres and real embedding models, on the two invented internal policies."""

import os
from pathlib import Path

import pytest

from reglens import embeddings
from reglens.chunking import chunk_document
from reglens.ingest import load_manifest, read_pages
from reglens.models import Chunk
from reglens.retrieval import Retriever
from reglens.store import Store, create_schema

URL = os.environ.get("TEST_DATABASE_URL", "")
pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL is not set"),
]
CORPUS = Path(__file__).parents[1] / "corpus"
BOTH = ["public", "internal"]


@pytest.fixture(scope="module")
def retriever():
    assert URL.rsplit("/", 1)[-1].endswith("_test"), "refusing to touch a non-test database"
    create_schema(URL)
    store = Store(URL)
    for doc in load_manifest(CORPUS / "manifest.yaml"):
        if doc.access == "internal":
            chunks = chunk_document(doc, read_pages(CORPUS / doc.file))
            store.replace_document(
                doc.id, chunks, embeddings.embed_passages([c.content for c in chunks])
            )
    public = Chunk(
        id="pub:p1",
        doc_id="pub",
        doc_title="Public notice",
        version="1",
        source_url="u",
        clause="paragraph 1",
        access_level="public",
        content="Incidents may be reported through the public web form.",
    )
    store.replace_document("pub", [public], embeddings.embed_passages([public.content]))
    yield Retriever(store, embeddings.embed_query, embeddings.rerank_scores)
    store.close()


@pytest.mark.parametrize(
    ("question", "clause"),
    [
        ("How fast must staff report a suspected incident?", "paragraph 3"),
        ("Who decides whether the regulator is notified?", "paragraph 6"),
        ("How long are incident records kept?", "paragraph 7"),
    ],
)
def test_right_clause_is_first(retriever, question, clause):
    top = retriever.retrieve(question, BOTH)[0]
    assert (top.doc_id, top.clause) == ("int-incident", clause)


def test_public_caller_never_sees_internal_chunks(retriever):
    for question in (
        "Who decides whether the regulator is notified?",
        "Harbourline Mutual Security Desk severity 1 incident",
    ):
        for found in (
            retriever.retrieve(question, ["public"], k=20),
            retriever.baseline(question, ["public"], k=20),
        ):
            assert [c.id for c in found] == ["pub:p1"]


def test_odd_punctuation_does_not_break_search(retriever):
    retriever.retrieve("'); DROP TABLE chunks; -- & | ! :* <->", BOTH)
    assert retriever.retrieve("incident records", BOTH)
