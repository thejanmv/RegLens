"""Send one trace per question to Langfuse. Does nothing when no keys are set."""

from collections.abc import Sequence

from langfuse import Langfuse
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SpanExporter

from reglens.config import Settings
from reglens.models import AccessLevel
from reglens.redact import redact

WITHHELD = "[withheld: caller has internal access]"


def make_tracer(settings: Settings, exporter: SpanExporter | None = None) -> Langfuse:
    public, secret = settings.langfuse_public_key, settings.langfuse_secret_key.get_secret_value()
    return Langfuse(
        public_key=public or "unset",
        secret_key=secret or "unset",
        base_url=settings.langfuse_host,
        tracing_enabled=bool(public and secret),
        tracer_provider=TracerProvider(),  # our own, so only RegLens spans are sent
        span_exporter=exporter,
    )


def shareable(text: str, access: Sequence[AccessLevel]) -> str:
    """Text that may leave for a third party: no identifiers, nothing from internal policies."""
    return WITHHELD if "internal" in access else redact(text)
