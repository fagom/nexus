"""AI observability: OpenTelemetry/OpenInference spans, sent to a self-hosted Langfuse.

Off unless NEXUS_LANGFUSE_HOST and both project keys are set (`./nexus observability up` writes
them). Nothing here is Langfuse-specific beyond the endpoint, so another OTLP backend also works.
"""

from __future__ import annotations

import base64
import logging
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

import httpx

from nexus.settings import get_settings

log = logging.getLogger("nexus.tracing")

_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="trace-forward")
_instrumented = False


@lru_cache
def _target() -> tuple[str, dict[str, str]] | None:
    s = get_settings()
    secret = s.langfuse_secret_key.get_secret_value()
    if not (s.langfuse_host and s.langfuse_public_key and secret):
        return None
    token = base64.b64encode(f"{s.langfuse_public_key}:{secret}".encode()).decode()
    return (s.langfuse_host.rstrip("/") + "/api/public/otel/v1/traces",
            {"Authorization": f"Basic {token}", "x-langfuse-ingestion-version": "4"})


def enabled() -> bool:
    return _target() is not None


def public_url() -> str | None:
    return get_settings().langfuse_host.rstrip("/") if enabled() else None


def setup() -> None:
    """Trace every LangChain/LangGraph call the API itself makes (interviewer, graders, live labs)."""
    global _instrumented
    target = _target()
    if target is None or _instrumented:
        return
    from openinference.instrumentation.langchain import LangChainInstrumentor
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    provider = TracerProvider(resource=Resource.create({"service.name": "nexus-api"}))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=target[0], headers=target[1])))
    LangChainInstrumentor().instrument(tracer_provider=provider)
    _instrumented = True


def config(name: str, **metadata) -> dict:
    """RunnableConfig that names a call, so traces read as more than 'ChatModel'."""
    return {"run_name": name, "metadata": metadata}


def labelled(spans: bytes, *, user: str, lab: str) -> bytes:
    """A lab's exported spans with the learner and lab attached."""
    from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest
    from opentelemetry.proto.common.v1.common_pb2 import AnyValue, KeyValue

    req = ExportTraceServiceRequest.FromString(spans)
    extra = [KeyValue(key=k, value=AnyValue(string_value=v)) for k, v in
             (("langfuse.user.id", user), ("langfuse.session.id", lab), ("langfuse.trace.name", f"lab {lab}"))]
    for resource in req.resource_spans:
        for scope in resource.scope_spans:
            for span in scope.spans:
                span.attributes.extend(extra)
    return req.SerializeToString()


def forward(spans: bytes, *, user: str, lab: str) -> None:
    """Send a lab run's spans on, without making the learner wait for it."""
    target = _target()
    if target is None:
        return

    def send() -> None:
        try:
            r = httpx.post(target[0], content=labelled(spans, user=user, lab=lab), timeout=10,
                           headers=target[1] | {"Content-Type": "application/x-protobuf"})
            r.raise_for_status()
        except Exception as e:  # noqa: BLE001 - tracing must never break a lab
            log.warning("could not forward lab spans: %s", type(e).__name__)

    _pool.submit(send)
