import hmac
import json
import logging
import time
import uuid
from collections import deque
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Lock
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from reglens import answer as answering
from reglens import embeddings
from reglens.config import get_settings
from reglens.llm import GroqClient, LLMUnavailable
from reglens.models import AccessLevel, AskRequest, AskResponse
from reglens.redact import redact
from reglens.retrieval import Retriever
from reglens.store import Store
from reglens.tracing import make_tracer, shareable

logger = logging.getLogger("reglens")
STATIC = Path(__file__).parent / "static"
PAGE_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


class RateLimiter:
    """One global window. Enough for a single instance, and it protects the model quota."""

    def __init__(self, per_minute: int) -> None:
        self._limit, self._hits, self._lock = per_minute, deque[float](), Lock()

    def allow(self, now: float) -> bool:
        with self._lock:
            while self._hits and now - self._hits[0] >= 60:
                self._hits.popleft()
            if len(self._hits) >= self._limit:
                return False
            self._hits.append(now)
            return True


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    store = Store(settings.database_url.get_secret_value())
    app.state.store = store
    embeddings.warm_up()
    app.state.retriever = Retriever(store, embeddings.embed_query, embeddings.rerank_scores)
    app.state.llm = GroqClient(
        settings.groq_api_key.get_secret_value(), settings.groq_base_url, settings.answer_model
    )
    app.state.limiter = RateLimiter(settings.requests_per_minute)
    app.state.tracer = make_tracer(settings)
    yield
    app.state.tracer.shutdown()  # sends anything still queued
    store.close()


app = FastAPI(title="RegLens", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


def caller_access(x_api_key: Annotated[str | None, Header()] = None) -> list[AccessLevel]:
    """Access comes from a secret the server checks, never from a role the caller claims."""
    expected = get_settings().internal_api_key.get_secret_value()
    if expected and x_api_key and hmac.compare_digest(x_api_key.encode(), expected.encode()):
        return ["public", "internal"]
    return ["public"]


@app.get("/", include_in_schema=False)
def page() -> FileResponse:
    return FileResponse(STATIC / "index.html", headers=PAGE_HEADERS)


@app.get("/health")
def health(request: Request) -> dict[str, str]:
    try:
        request.app.state.store.ping()
    except Exception as exc:
        raise HTTPException(503, "database unavailable") from exc
    return {"status": "ok"}


@app.post("/ask")
def ask(
    body: AskRequest, request: Request, access: Annotated[list[AccessLevel], Depends(caller_access)]
) -> AskResponse:
    state = request.app.state
    started = time.perf_counter()
    if not state.limiter.allow(time.monotonic()):
        raise HTTPException(429, "Too many questions right now. Try again in a minute.")
    trace_id = uuid.uuid4().hex
    question = redact(body.question)
    log: dict[str, object] = {"trace_id": trace_id, "access": access, "question": question}
    verified = None
    outcome = "error"
    with state.tracer.start_as_current_observation(
        name="ask", trace_context={"trace_id": trace_id}, input=shareable(question, access)
    ) as trace:
        try:
            with state.tracer.start_as_current_observation(
                name="retrieve", as_type="retriever"
            ) as step:
                chunks = state.retriever.retrieve(question, access)
                log["retrieved"] = [c.id for c in chunks]
                step.update(output=log["retrieved"])
            outcome = "nothing_retrieved"
            if chunks:
                outcome = "error"
                with state.tracer.start_as_current_observation(
                    name="generate", as_type="generation", model=state.llm.model
                ) as step:
                    completion = answering.generate(state.llm, question, chunks)
                    usage = {"input": completion.input_tokens, "output": completion.output_tokens}
                    step.update(output=shareable(completion.text, access), usage_details=usage)
                log["tokens"] = usage
                verified = answering.verify(completion.text, chunks)
                outcome = "answered" if verified else answering.decline_reason(completion.text)
        except LLMUnavailable as exc:
            log["error"] = str(exc)
            raise HTTPException(503, "The model is unavailable. Try again shortly.") from exc
        finally:
            log |= {
                "outcome": outcome,
                "latency_ms": round((time.perf_counter() - started) * 1000),
            }
            shown = verified[0].answer if verified else answering.NOT_FOUND
            trace.update(
                output=None if outcome == "error" else shareable(shown, access),
                metadata={"outcome": outcome, "access": ",".join(access)},
            )
            logger.info(json.dumps(log))
    if verified is None:
        return AskResponse(
            answered=False,
            answer=answering.NOT_FOUND,
            citations=[],
            confidence=None,
            trace_id=trace_id,
        )
    draft, citations = verified
    return AskResponse(
        answered=True,
        answer=draft.answer,
        citations=citations,
        confidence=draft.confidence,
        trace_id=trace_id,
    )
