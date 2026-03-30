# livekit-demo

Voice support demo for Acme Co. built with LiveKit Agents, OpenAI, and Braintrust.

## Architecture

This project has three moving parts:

- `agent/`: the LiveKit voice agent runtime, support tools, prompt registration, and Braintrust tracing setup
- `web/`: a small Next.js app that starts a LiveKit room, connects the browser participant, and shows transcripts/tool activity
- `evals/`: Braintrust evals that exercise the same support logic outside the live voice flow

The happy path is intentionally simple:

1. The browser joins a LiveKit room from `web/`.
2. The Python worker in `agent/` joins that room and runs the voice agent.
3. LiveKit emits OpenTelemetry spans for the voice session, and Braintrust receives them through the configured span processor.

## Repo Layout

- `agent/main.py`: worker startup, LiveKit session entrypoint, realtime session events
- `agent/tracing.py`: Braintrust OpenTelemetry setup
- `agent/tools.py`: support-domain tools exposed to the model
- `agent/prompt.py`: shared system prompt and prompt registration
- `web/src/components/voice-demo.tsx`: browser demo shell
- `evals/support_eval.py`: Braintrust eval runner

## Requirements

- Python 3.11+
- Node.js 18+
- `uv`
- `pnpm`
- Braintrust CLI: `bt`

## Environment

Create `.env` in the repo root and fill in:

```dotenv
OPENAI_API_KEY=
BRAINTRUST_API_KEY=
BRAINTRUST_PROJECT=livekit-demo
BRAINTRUST_PARENT=project_name:livekit-demo
LIVEKIT_URL=
LIVEKIT_API_KEY=
LIVEKIT_API_SECRET=
LIVEKIT_ROOM_PREFIX=acme-support
LIVEKIT_AGENT_NAME=acme-voice-agent
```

For the web app, create `web/.env.local`:

```dotenv
NEXT_PUBLIC_LIVEKIT_URL=
LIVEKIT_API_KEY=
LIVEKIT_API_SECRET=
LIVEKIT_ROOM_PREFIX=acme-support
LIVEKIT_AGENT_NAME=acme-voice-agent
```

`NEXT_PUBLIC_LIVEKIT_URL` should point at the same LiveKit instance as `LIVEKIT_URL`.

## One-Time Setup

Install Python dependencies:

```bash
uv sync
```

Install web dependencies:

```bash
cd web
pnpm install
cd ..
```

Initialize Braintrust:

```bash
bt projects create livekit-demo
bt switch livekit-demo
bt status
```

If the project already exists, `bt switch livekit-demo` is enough.

## Run Locally

Start the agent worker in one terminal:

```bash
uv run python agent/main.py dev
```

Start the web app in a second terminal:

```bash
cd web
pnpm dev
```

Then open the local Next.js app, start a session, and speak to the agent.

## Tracing

Braintrust traces are exported from the LiveKit job process, not just the parent worker process. That means tracing must be initialized inside the spawned job lifecycle as well as during top-level startup.

Inspect recent traces with:

```bash
bt view logs --project livekit-demo --limit 10
bt view trace <root_span_id> --project livekit-demo
```

Useful checks:

- if the agent works but no traces appear, confirm `BRAINTRUST_API_KEY` and `BRAINTRUST_PARENT`
- if the web app cannot connect, confirm `NEXT_PUBLIC_LIVEKIT_URL` in `web/.env.local`
- if the browser joins but the agent does not, confirm `LIVEKIT_AGENT_NAME` matches on both the Python and web sides

## Evals

Push the eval dataset:

```bash
bt sync push dataset:acme-voice-eval \
  --in data/eval-dataset.jsonl \
  --project livekit-demo
```

Run evals:

```bash
uv run bt eval --language python evals/support_eval.py --project livekit-demo
```

Verify prompt registration if needed:

```bash
bt prompts list --project livekit-demo
bt prompts view support-agent --project livekit-demo
```

## Notes

- LiveKit is responsible for most of the span tree you see in Braintrust.
- The browser UI is intentionally thin: audio and orchestration happen in LiveKit, not in the Next.js app.
- The current working version favors LiveKit's built-in voice tracing over custom span wiring.
# livekit-demo
