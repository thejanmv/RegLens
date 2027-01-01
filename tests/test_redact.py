import pytest

from reglens.redact import redact


@pytest.mark.parametrize(
    ("text", "label"),
    [
        ("mail jo.b@example.com.au now", "EMAIL"),
        ("call 0412 345 678", "PHONE"),
        ("call +61 2 9999 1234", "PHONE"),
        ("TFN 123 456 782", "TFN"),
        ("medicare 2123 45670 1", "MEDICARE"),
        ("card 4111 1111 1111 1111", "CARD"),
    ],
)
def test_identifiers_are_removed(text, label):
    out = redact(text)
    assert f"[{label}]" in out
    assert not any(ch.isdigit() for ch in out)


def test_regulatory_text_is_untouched():
    text = "Does CPS 234 paragraph 35 require notice within 72 hours from 1 July 2026?"
    assert redact(text) == text
