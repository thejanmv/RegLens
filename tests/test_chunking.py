from reglens.chunking import MAX_CHARS, chunk_document
from reglens.models import Document


def make(numbering: str = "numbered") -> Document:
    return Document.model_validate(
        dict(
            id="d",
            title="Doc",
            version="1",
            file="x",
            source_url="u",
            numbering=numbering,
            access="public",
        )
    )


def test_clauses_headings_subitems_and_pages():
    pages = [
        "Contents page\nAuthority\n1. This standard is made under the Act.\nApplication\n"
        "2. It applies to:\n(a) banks; and\n(b) insurers.",
        "continued on the next page.\nNotification\n3. Notify APRA within 72 hours.",
    ]
    chunks = chunk_document(make(), pages)
    assert [c.clause for c in chunks] == ["paragraph 1", "paragraph 2", "paragraph 3"]
    assert [c.heading for c in chunks] == ["Authority", "Application", "Notification"]
    assert [c.page for c in chunks] == [1, 1, 2]
    assert "(b) insurers." in chunks[1].content
    assert "continued on the next page." in chunks[1].content
    assert "Notification" not in chunks[1].content


def test_out_of_sequence_numbers_are_not_clauses():
    chunks = chunk_document(make(), ["1. First.\n14. A footnote.\n2. Second."])
    assert [c.clause for c in chunks] == ["paragraph 1", "paragraph 2"]
    assert "14. A footnote." in chunks[0].content


def test_long_clause_is_split_but_keeps_its_label():
    chunks = chunk_document(make(), ["1. " + "word " * 1000])
    assert len(chunks) > 1
    assert {c.clause for c in chunks} == {"paragraph 1"}
    assert len({c.id for c in chunks}) == len(chunks)
    assert all(len(c.content) <= MAX_CHARS for c in chunks)
    assert sum(c.content.count("word") for c in chunks) == 1000


def test_page_mode_skips_near_empty_pages():
    chunks = chunk_document(
        make("pages"), ["12", "Guidance text. " * 20, "Glossary ........ 3\n" * 9]
    )
    assert [c.clause for c in chunks] == ["PDF page 2"]


def test_footers_footnotes_and_attachment():
    pages = [
        "Reporting\n1. Report it to the Board,1 and\nkeep a record\n"
        "1 Board means the directors\nof the entity.\n"
        "Authorised Version F2026L00475 registered 29/04/2026\nJuly 2026\nCPS 230 \u2013 6",
        "for seven years.\n2. Review yearly.\nAttachment \u2013 Exempt providers\nCentral banks",
    ]
    first, second, attachment = chunk_document(make(), pages)
    assert "keep a record\nfor seven years." in first.content
    assert first.content.endswith("Footnote 1: Board means the directors\nof the entity.")
    assert second.content == "Review yearly."
    assert second.heading == "Reporting"
    assert attachment.clause == "Attachment"
    assert "Central banks" in attachment.content
