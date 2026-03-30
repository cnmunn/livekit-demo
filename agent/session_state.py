from __future__ import annotations

from dataclasses import dataclass, field
from io import BytesIO
from time import time
from typing import Any
from uuid import uuid4

from agent.events import build_event


@dataclass
class TurnState:
    turn_id: str
    index: int
    user_text: str = ""
    agent_text: str = ""
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    agent_audio: BytesIO = field(default_factory=BytesIO)


@dataclass
class SessionState:
    room_name: str
    user_participant_id: str
    agent_participant_id: str
    session_id: str = field(default_factory=lambda: str(uuid4()))
    started_at: float = field(default_factory=time)
    root_span_id: str | None = None
    turns: list[TurnState] = field(default_factory=list)
    user_audio_pcm: BytesIO = field(default_factory=BytesIO)
    agent_audio_pcm: BytesIO = field(default_factory=BytesIO)
    pending_events: list[dict[str, Any]] = field(default_factory=list)

    def current_turn(self) -> TurnState | None:
        if not self.turns:
            return None
        return self.turns[-1]

    def start_turn(self) -> TurnState:
        turn = TurnState(turn_id=f"turn-{len(self.turns) + 1}", index=len(self.turns) + 1)
        self.turns.append(turn)
        return turn

    def emit(self, event_type: str, **payload: Any) -> dict[str, Any]:
        event = build_event(event_type, **payload)
        self.pending_events.append(event)
        return event

    def duration_seconds(self) -> float:
        return round(time() - self.started_at, 2)
