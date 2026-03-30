from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Literal


EventType = Literal[
    "session_started",
    "stt_transcript",
    "tool_call",
    "tool_result",
    "tts_text",
    "turn_audio_ready",
    "session_finalizing",
    "session_ended",
    "error",
]


@dataclass(frozen=True)
class SessionEvent:
    type: EventType
    payload: dict[str, Any]
    version: int = 1

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        flattened = {"type": data["type"], "version": data["version"]}
        flattened.update(data["payload"])
        return flattened


def build_event(event_type: EventType, **payload: Any) -> dict[str, Any]:
    return SessionEvent(type=event_type, payload=payload).to_dict()
