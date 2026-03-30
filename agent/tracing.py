from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Any, Iterator

from agent.session_state import SessionState

_TRACING_PROVIDER: Any | None = None


def init_tracing() -> Any:
    global _TRACING_PROVIDER

    if _TRACING_PROVIDER is not None:
        return _TRACING_PROVIDER

    from braintrust.otel import BraintrustSpanProcessor
    from livekit.agents import telemetry
    from opentelemetry.sdk.trace import TracerProvider

    parent = os.environ.get("BRAINTRUST_PARENT")
    if not parent:
        project_name = os.environ.get("BRAINTRUST_PROJECT", "livekit-demo")
        parent = f"project_name:{project_name}"

    provider = TracerProvider()
    provider.add_span_processor(
        BraintrustSpanProcessor(
            api_key=os.environ["BRAINTRUST_API_KEY"],
            parent=parent,
        )
    )
    telemetry.set_tracer_provider(provider)
    _TRACING_PROVIDER = provider
    return provider


@contextmanager
def session_finalize_span(session: SessionState) -> Iterator[dict[str, Any]]:
    metadata = {
        "session.id": session.session_id,
        "session.room_name": session.room_name,
        "session.total_turns": len(session.turns),
    }
    try:
        yield metadata
        metadata["session.audio_status"] = "attached"
    except Exception as exc:
        metadata["session.audio_status"] = "failed"
        metadata["error"] = str(exc)
        raise


def finalize_session_audio(session: SessionState) -> dict[str, Any]:
    # This is the handoff point where the live stream is already done, but the
    # root session span is still open while we assemble and attach the final WAV.
    with session_finalize_span(session) as metadata:
        metadata["session.duration_s"] = session.duration_seconds()
        metadata["session.resolution_status"] = "resolved"
        metadata["session.audio_bytes"] = len(session.user_audio_pcm.getbuffer()) + len(
            session.agent_audio_pcm.getbuffer()
        )
        return metadata
