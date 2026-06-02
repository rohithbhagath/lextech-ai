import functools
import logging
import os
import time
from typing import Any, Callable

from langfuse import Langfuse
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor

logger = logging.getLogger(__name__)

# --- OpenTelemetry Initializer ---
# Set globally on startup
provider = TracerProvider()
processor = SimpleSpanProcessor(ConsoleSpanExporter())
provider.add_span_processor(processor)
trace.set_tracer_provider(provider)

# Get default tracer
tracer = trace.get_tracer("lextech-agent-tracer")

# --- Langfuse Client Initializer ---
langfuse_public = os.getenv("LANGFUSE_PUBLIC_KEY", "")
langfuse_secret = os.getenv("LANGFUSE_SECRET_KEY", "")
langfuse_host = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")

if langfuse_public and langfuse_secret:
    langfuse_client = Langfuse(
        public_key=langfuse_public, secret_key=langfuse_secret, host=langfuse_host
    )
else:
    # Local placeholder if Langfuse key is missing
    langfuse_client = None


# --- Unified Latency Tracing Decorator ---
def trace_span(name: str):
    """
    Decorator tracking execution latency.
    Logs spans concurrently to OpenTelemetry console, Langfuse trace dashboard, and LangSmith (via env hooks).
    """

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        if asyncio_is_coroutine(func):

            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs) -> Any:
                # OpenTelemetry span
                with tracer.start_as_current_span(name) as otel_span:
                    start_time = time.time()

                    # Track OpenTelemetry attributes
                    otel_span.set_attribute("function.name", func.__name__)

                    # Langfuse tracking
                    lf_span = None
                    if langfuse_client:
                        try:
                            lf_span = langfuse_client.span(
                                name=name, metadata={"args": str(args[:1])}
                            )
                        except Exception as e:
                            logger.debug(f"Langfuse span creation failed: {e}")

                    try:
                        result = await func(*args, **kwargs)

                        latency = (time.time() - start_time) * 1000
                        otel_span.set_attribute("latency_ms", latency)
                        logger.info(
                            f"[TRACING] Async {name} completed in {latency:.2f}ms"
                        )

                        if lf_span:
                            try:
                                lf_span.end(output=str(result)[:200])
                            except Exception:
                                pass

                        return result
                    except Exception as e:
                        otel_span.record_exception(e)
                        otel_span.set_status(
                            trace.status.Status(trace.status.StatusCode.ERROR, str(e))
                        )
                        if lf_span:
                            try:
                                lf_span.end(level="ERROR", status_message=str(e))
                            except Exception:
                                pass
                        raise e

            return async_wrapper
        else:

            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs) -> Any:
                with tracer.start_as_current_span(name) as otel_span:
                    start_time = time.time()
                    otel_span.set_attribute("function.name", func.__name__)

                    lf_span = None
                    if langfuse_client:
                        try:
                            lf_span = langfuse_client.span(
                                name=name, metadata={"args": str(args[:1])}
                            )
                        except Exception as e:
                            logger.debug(f"Langfuse span creation failed: {e}")

                    try:
                        result = func(*args, **kwargs)

                        latency = (time.time() - start_time) * 1000
                        otel_span.set_attribute("latency_ms", latency)
                        logger.info(
                            f"[TRACING] Sync {name} completed in {latency:.2f}ms"
                        )

                        if lf_span:
                            try:
                                lf_span.end(output=str(result)[:200])
                            except Exception:
                                pass

                        return result
                    except Exception as e:
                        otel_span.record_exception(e)
                        otel_span.set_status(
                            trace.status.Status(trace.status.StatusCode.ERROR, str(e))
                        )
                        if lf_span:
                            try:
                                lf_span.end(level="ERROR", status_message=str(e))
                            except Exception:
                                pass
                        raise e

            return sync_wrapper

    return decorator


def asyncio_is_coroutine(func) -> bool:
    import asyncio

    return asyncio.iscoroutinefunction(func)
