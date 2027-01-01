import json

import pytest
from fastapi.testclient import TestClient
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from pydantic import SecretStr

from reglens import api
from reglens.config import Settings
from reglens.llm import Completion, LLMUnavailable
from reglens.models import Chunk
from reglens.tracing import WITHHELD, make_tracer

CHUNK = Chunk(
    id="d:p3",
    doc_id="d",
    doc_title="Doc",
    version="1",
    source_url="u",
    clause="paragraph 3",
    page=2,
    access_level="public",
    content="An entity must notify APRA within 72 hours.",
)
GOOD = json.dumps(
    dict(
        answerable=True,
        answer="Within 72 hours.",
        confidence="high",
        citations=[dict(passage="P1", quote="must notify APRA within 72 hours")],
    )
)


class FakeRetriever:
    def __init__(self, chunks):
        self.chunks, self.calls = chunks, []

    def retrieve(self, question, access):
        self.calls.append((question, access))
        return self.chunks


class FakeLLM:
    model = "fake"

    def __init__(self, reply):
        self.reply, self.calls = reply, 0

    def complete_json(self, system, user, schema):
        self.calls += 1
        if isinstance(self.reply, Exception):
            raise self.reply
        return Completion(self.reply, 100, 20)


@pytest.fixture
def setup(monkeypatch):
    settings = Settings(_env_file=None, internal_api_key=SecretStr("test-internal"))
    monkeypatch.setattr(api, "get_settings", lambda: settings)

    def make(chunks=(CHUNK,), reply=GOOD, limit=100):
        state = api.app.state
        state.retriever, state.llm = FakeRetriever(list(chunks)), FakeLLM(reply)
        state.limiter = api.RateLimiter(limit)
        state.tracer = make_tracer(Settings(_env_file=None))
        return TestClient(api.app), state  # no context manager: lifespan is not run

    return make


def ask(client, question="When must an entity notify APRA?", **headers):
    return client.post("/ask", json={"question": question}, headers=headers)


def test_answer_has_citation_and_notice(setup):
    client, _ = setup()
    body = ask(client).json()
    assert body["answered"] and body["citations"][0]["clause"] == "paragraph 3"
    assert "Not legal advice" in body["notice"]


def test_declines_without_calling_the_model_when_nothing_is_retrieved(setup):
    client, state = setup(chunks=())
    body = ask(client).json()
    assert body["answered"] is False and body["citations"] == []
    assert state.llm.calls == 0


def test_declines_on_invented_citation(setup):
    client, _ = setup(reply=GOOD.replace('72 hours"}', '24 hours"}'))
    body = ask(client).json()
    assert body["answered"] is False
    assert "24" not in body["answer"]


@pytest.mark.parametrize(
    ("headers", "expected"),
    [
        ({}, ["public"]),
        ({"X-API-Key": "wrong"}, ["public"]),
        ({"X-Role": "internal"}, ["public"]),
        ({"X-API-Key": "test-internal"}, ["public", "internal"]),
    ],
)
def test_access_needs_the_server_secret(setup, headers, expected):
    client, state = setup()
    ask(client, **headers)
    assert state.retriever.calls[0][1] == expected


def test_identifiers_never_reach_retrieval_or_logs(setup, caplog):
    client, state = setup()
    with caplog.at_level("INFO", logger="reglens"):
        ask(client, "My email is jo@example.com, when must we notify APRA?")
    assert "jo@example.com" not in state.retriever.calls[0][0]
    assert caplog.records and "jo@example.com" not in caplog.text


def test_provider_failure_is_503_not_an_answer(setup):
    client, _ = setup(reply=LLMUnavailable("provider returned 429"))
    assert ask(client).status_code == 503


def test_rate_limit_and_validation(setup):
    client, _ = setup(limit=1)
    assert ask(client, "hi").status_code == 422
    assert ask(client).status_code == 200
    assert ask(client).status_code == 429


def test_page_is_served_with_ai_notice_and_locked_down_scripts(setup):
    client, _ = setup()
    page = client.get("/")
    assert page.status_code == 200
    assert "You are using an AI system" in page.text
    assert "default-src 'self'" in page.headers["content-security-policy"]
    for asset in ("/static/app.js", "/static/style.css"):
        assert asset in page.text
        assert client.get(asset).status_code == 200


def test_page_never_inserts_model_text_as_html():
    script = (api.STATIC / "app.js").read_text()
    assert not any(s in script for s in ("innerHTML", "outerHTML", "insertAdjacentHTML"))


@pytest.fixture
def traced(setup):
    def make(**kwargs):
        client, state = setup(**kwargs)
        spans = InMemorySpanExporter()
        # A fresh key each time: the library keeps one client per public key.
        keys = Settings(
            _env_file=None,
            langfuse_public_key=f"pk-test-{id(spans)}",
            langfuse_secret_key=SecretStr("sk-test"),
        )
        state.tracer = make_tracer(keys, spans)

        def sent():
            state.tracer.flush()
            return {s.name: s for s in spans.get_finished_spans()}

        return client, sent

    return make


def test_trace_has_each_step_and_the_id_the_user_sees(traced):
    client, sent = traced()
    body = ask(client).json()
    spans = sent()
    assert set(spans) == {"ask", "retrieve", "generate"}
    assert {f"{s.context.trace_id:032x}" for s in spans.values()} == {body["trace_id"]}
    assert "d:p3" in str(spans["retrieve"].attributes)
    assert "answered" in str(spans["ask"].attributes)


def test_trace_has_no_identifiers_and_no_internal_text(traced):
    client, sent = traced()
    ask(client, "My email is jo@example.com, when must we notify APRA?")
    text = " ".join(str(s.attributes) for s in sent().values())
    assert "[EMAIL]" in text and "jo@example.com" not in text

    client, sent = traced()
    ask(client, "When must an entity notify APRA?", **{"X-API-Key": "test-internal"})
    text = " ".join(str(s.attributes) for s in sent().values())
    assert WITHHELD in text
    assert "72 hours" not in text and "notify APRA" not in text


def test_trace_says_why_it_declined(traced):
    client, sent = traced(reply=GOOD.replace('72 hours"}', '24 hours"}'))
    ask(client)
    assert "citation_check_failed" in str(sent()["ask"].attributes)


def test_provider_failure_is_traced(traced):
    client, sent = traced(reply=LLMUnavailable("provider returned 429"))
    assert ask(client).status_code == 503
    assert "error" in str(sent()["ask"].attributes)
