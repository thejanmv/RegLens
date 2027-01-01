import json

from reglens.answer import build_prompt, verify
from reglens.models import Chunk


def chunk(content: str, clause: str = "paragraph 3") -> Chunk:
    return Chunk(
        id="d:p3",
        doc_id="d",
        doc_title="Doc",
        version="1",
        source_url="u",
        clause=clause,
        page=2,
        access_level="public",
        content=content,
    )


CHUNKS = [chunk("An entity must notify APRA\nas soon as possible and no later than 72 hours.")]


def draft(**over):
    base = dict(
        answerable=True,
        answer="Within 72 hours.",
        confidence="high",
        citations=[dict(passage="P1", quote="notify APRA as soon as possible")],
    )
    return json.dumps(base | over)


def test_real_quote_is_accepted_across_line_breaks():
    result = verify(draft(), CHUNKS)
    assert result is not None
    assert result[1][0].clause == "paragraph 3"


def test_rejected_answers():
    bad = {
        "invented quote": draft(
            citations=[dict(passage="P1", quote="notify APRA within 24 hours")]
        ),
        "trivial quote": draft(citations=[dict(passage="P1", quote="must")]),
        "no citations": draft(citations=[]),
        "one good, one bad": draft(
            citations=[
                dict(passage="P1", quote="notify APRA as soon as possible"),
                dict(passage="P1", quote="penalties apply to directors"),
            ]
        ),
        "declined": draft(answerable=False),
        "not json": "Sure! Here is the answer",
    }
    for name, raw in bad.items():
        assert verify(raw, CHUNKS) is None, name


def test_passages_sit_before_the_question_and_are_labelled():
    prompt = build_prompt("When?", CHUNKS)
    assert prompt.index("[P1] Doc, paragraph 3") < prompt.index("END OF PASSAGES")
    assert prompt.endswith("QUESTION\nWhen?")


def test_real_quote_with_wrong_label_points_to_where_it_is():
    other = chunk("The Board is ultimately responsible for security.", "paragraph 9")
    raw = draft(citations=[dict(passage="P1", quote="Board is ultimately responsible")])
    result = verify(raw, [*CHUNKS, other])
    assert result is not None
    assert result[1][0].clause == "paragraph 9"


def test_changed_number_or_shortened_quote_is_rejected():
    for quote in ("no later than 24 hours", "An entity must notify APRA ... 72 hours"):
        assert verify(draft(citations=[dict(passage="P1", quote=quote)]), CHUNKS) is None
