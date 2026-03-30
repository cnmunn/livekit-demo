from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from agent.tools import get_openai_tool_definitions


@dataclass(frozen=True)
class PipelineConfig:
    stt_model: str = "whisper-1"
    llm_model: str = "gpt-4o"
    tts_model: str = "tts-1"
    tts_voice: str = "alloy"
    vad: str = "silero"


def build_pipeline_config() -> dict[str, Any]:
    config = PipelineConfig()
    return {
        "stt": {"provider": "openai", "model": config.stt_model},
        "llm": {
            "provider": "openai",
            "model": config.llm_model,
            "tools": get_openai_tool_definitions(),
        },
        "tts": {"provider": "openai", "model": config.tts_model, "voice": config.tts_voice},
        "vad": {"provider": config.vad},
    }
