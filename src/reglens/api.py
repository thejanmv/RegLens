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
    app.state.retriever = Retriever(store, embeddings.embed_query, embeddings.rerank_scores)
    app.state.llm = GroqClient(
        settings.groq_api_key.get_secret_value(), settings.groq_base_url, settings.answer_model
    )
    app.state.limiter = RateLimiter(settings.requests_per_minute)
    yield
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
    chunks = state.retriever.retrieve(question, access)
    log: dict[str, object] = {
        "trace_id": trace_id,
        "access": access,
        "question": question,
        "retrieved": [c.id for c in chunks],
    }
    verified = None
    try:
        if chunks:
            completion = answering.generate(state.llm, question, chunks)
            verified = answering.verify(completion.text, chunks)
            log |= {
                "input_tokens": completion.input_tokens,
                "output_tokens": completion.output_tokens,
            }
    except LLMUnavailable as exc:
        log["error"] = str(exc)
        raise HTTPException(503, "The model is unavailable. Try again shortly.") from exc
    finally:
        log |= {
            "answered": verified is not None,
            "latency_ms": round((time.perf_counter() - started) * 1000),
        }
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
