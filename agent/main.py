from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from livekit.agents import AutoSubscribe, JobContext, JobProcess, WorkerOptions, cli, function_tool
from livekit.agents.voice import Agent, AgentSession
from livekit.agents.voice.events import (
    CloseEvent,
    ConversationItemAddedEvent,
    ErrorEvent,
    FunctionToolsExecutedEvent,
    UserInputTranscribedEvent,
)
from livekit.agents.voice.room_io import RoomOptions
from livekit.plugins import openai, silero

ROOT = Path(__file__).resolve().parent.parent

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent.data import CURRENT_USER
from agent.prompt import SYSTEM_PROMPT, ensure_prompt_registered
from agent.tools import check_return_policy, list_orders, lookup_order, search_kb
from agent.tracing import init_tracing


ENV_PATH = ROOT / ".env"
SESSION_EVENTS_TOPIC = "session-events"


def load_environment() -> None:
    load_dotenv(ENV_PATH)


def validate_environment() -> None:
    required = [
        "OPENAI_API_KEY",
        "BRAINTRUST_API_KEY",
        "LIVEKIT_URL",
        "LIVEKIT_API_KEY",
        "LIVEKIT_API_SECRET",
    ]
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")


def prewarm(proc: JobProcess) -> None:
    load_environment()
    init_tracing()
    proc.userdata["vad"] = silero.VAD.load()


async def publish_event(ctx: JobContext, payload: dict[str, object]) -> None:
    await ctx.room.local_participant.publish_data(
        json.dumps(payload),
        reliable=True,
        topic=SESSION_EVENTS_TOPIC,
    )


def publish_event_soon(ctx: JobContext, payload: dict[str, object]) -> None:
    asyncio.create_task(publish_event(ctx, payload))


class SupportAgent(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=SYSTEM_PROMPT)

    @function_tool
    async def list_orders(self) -> str:
        """List the current user's visible Acme orders."""
        return json.dumps(list_orders())

    @function_tool
    async def lookup_order(self, order_id: str) -> str:
        """Look up a visible order by order ID."""
        return json.dumps(lookup_order(order_id))

    @function_tool
    async def search_kb(self, query: str) -> str:
        """Search the Acme support knowledge base."""
        return json.dumps(search_kb(query))

    @function_tool
    async def check_return_policy(self, category: str) -> str:
        """Check the return policy for a supported category."""
        return json.dumps(check_return_policy(category))


def _on_user_input_transcribed(ctx: JobContext, event: UserInputTranscribedEvent) -> None:
    if not event.is_final:
        return

    publish_event_soon(
        ctx,
        {
            "type": "user_transcript",
            "version": 1,
            "turnId": f"turn-{int(event.created_at * 1000)}",
            "text": event.transcript,
        },
    )


def _on_conversation_item_added(ctx: JobContext, event: ConversationItemAddedEvent) -> None:
    item = event.item
    if getattr(item, "role", None) == "assistant":
        text = item.text_content
        if text:
            publish_event_soon(
                ctx,
                {
                    "type": "agent_response",
                    "version": 1,
                    "turnId": f"turn-{int(event.created_at * 1000)}",
                    "text": text,
                },
            )


def _on_function_tools_executed(ctx: JobContext, event: FunctionToolsExecutedEvent) -> None:
    for function_call, function_output in event.zipped():
        try:
            parsed_args = json.loads(function_call.arguments or "{}")
        except json.JSONDecodeError:
            parsed_args = {"raw": function_call.arguments}

        publish_event_soon(
            ctx,
            {
                "type": "tool_call",
                "version": 1,
                "turnId": function_call.call_id,
                "name": function_call.name,
                "args": parsed_args,
            },
        )

        if function_output is not None:
            try:
                result = json.loads(function_output.output)
            except json.JSONDecodeError:
                result = {"raw": function_output.output}

            publish_event_soon(
                ctx,
                {
                    "type": "tool_result",
                    "version": 1,
                    "turnId": function_call.call_id,
                    "name": function_call.name,
                    "result": result,
                },
            )


def _on_error(ctx: JobContext, event: ErrorEvent) -> None:
    publish_event_soon(
        ctx,
        {
            "type": "error",
            "version": 1,
            "scope": "session",
            "message": str(event.error),
        },
    )


def _on_close(ctx: JobContext, event: CloseEvent) -> None:
    if event.error:
        publish_event_soon(
            ctx,
            {
                "type": "error",
                "version": 1,
                "scope": "session",
                "message": str(event.error),
            },
        )


async def entrypoint(ctx: JobContext) -> None:
    load_environment()
    validate_environment()
    init_tracing()

    await ctx.connect(auto_subscribe=AutoSubscribe.SUBSCRIBE_ALL)
    participant = await ctx.wait_for_participant()

    session = AgentSession(
        vad=ctx.proc.userdata["vad"],
        stt=openai.STT(model="gpt-4o-mini-transcribe"),
        llm=openai.LLM(model="gpt-4o-mini"),
        tts=openai.TTS(model="gpt-4o-mini-tts", voice="ash"),
    )

    session.on("user_input_transcribed", lambda event: _on_user_input_transcribed(ctx, event))
    session.on("conversation_item_added", lambda event: _on_conversation_item_added(ctx, event))
    session.on("function_tools_executed", lambda event: _on_function_tools_executed(ctx, event))
    session.on("error", lambda event: _on_error(ctx, event))
    session.on("close", lambda event: _on_close(ctx, event))

    await session.start(
        SupportAgent(),
        room=ctx.room,
        room_options=RoomOptions(participant_identity=participant.identity),
    )

    greeting = (
        f"Hello {CURRENT_USER.name}. Thanks for calling Acme Support. "
        "I can help with order status, return policies, and support articles. How can I help today?"
    )
    await session.say(greeting)

    session_closed = asyncio.Event()
    session.on("close", lambda _: session_closed.set())
    await session_closed.wait()


def main() -> None:
    load_environment()
    validate_environment()
    init_tracing()
    try:
        ensure_prompt_registered()
    except Exception as exc:
        print(f"Warning: failed to register Braintrust prompt: {exc}", file=sys.stderr)
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            prewarm_fnc=prewarm,
            agent_name=os.environ.get("LIVEKIT_AGENT_NAME", "acme-voice-agent"),
            ws_url=os.environ["LIVEKIT_URL"],
            api_key=os.environ["LIVEKIT_API_KEY"],
            api_secret=os.environ["LIVEKIT_API_SECRET"],
        )
    )


if __name__ == "__main__":
    main()
