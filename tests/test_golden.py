"""The answer key must match the documents, or every eval score is meaningless."""

import re
from pathlib import Path

import pytest
import yaml

from reglens.chunking import chunk_document
from reglens.ingest import load_manifest, read_pages

ROOT = Path(__file__).parents[1]
QUESTIONS = yaml.safe_load((ROOT / "evals/golden.yaml").read_text())["questions"]
DOCS = {d.id: d for d in load_manifest(ROOT / "corpus/manifest.yaml")}


def squash(text):
    return re.sub(r"\s+", " ", text).lower()


@pytest.fixture(scope="module")
def clauses():
    missing = [d.file for d in DOCS.values() if not (ROOT / "corpus" / d.file).exists()]
    if missing:
        pytest.skip(f"source documents not downloaded: {missing}")
    found: dict[tuple[str, str], str] = {}
    for doc in DOCS.values():
        for c in chunk_document(doc, read_pages(ROOT / "corpus" / doc.file)):
            key = (c.doc_id, c.clause)
            found[key] = f"{found.get(key, '')} {c.content}"
    return found


def test_set_has_the_planned_shape():
    assert len(QUESTIONS) == 40
    assert sum(not q["expect"] for q in QUESTIONS) == 10
    assert len({q["id"] for q in QUESTIONS}) == 40


def test_every_expected_clause_exists_and_holds_the_evidence(clauses):
    for q in QUESTIONS:
        for e in q["expect"]:
            assert (e["doc"], e["clause"]) in clauses, q["id"]
            if q["access"] == "public":
                assert DOCS[e["doc"]].access == "public", q["id"]
        if "evidence" in q:
            first = q["expect"][0]
            text = clauses[first["doc"], first["clause"]]
            assert squash(q["evidence"]) in squash(text), q["id"]


def test_standards_split_into_every_clause(clauses):
    for doc, last in (("cps-230", 61), ("cps-234", 36)):
        numbers = {c for d, c in clauses if d == doc and c.startswith("paragraph")}
        assert numbers == {f"paragraph {n}" for n in range(1, last + 1)}
