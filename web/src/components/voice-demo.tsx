"use client";

import { useEffect, useRef, useState } from "react";

import { Room, RoomEvent, Track, type RemoteTrack } from "livekit-client";

import type { SessionEvent } from "@/lib/session-events";

type ConnectionState = "disconnected" | "connecting" | "connected" | "error";
type ToolActivity = {
  id: string;
  name: string;
  args?: Record<string, unknown>;
  result?: Record<string, unknown>;
};

const SUGGESTIONS = [
  "Can you check the status of order ORD-1234?",
  "What's the return policy for electronics?",
  "How do I track a processing order?",
];

function roomNameForSession() {
  return `acme-support-${Date.now()}`;
}

export function VoiceDemo() {
  const [connectionState, setConnectionState] = useState<ConnectionState>("disconnected");
  const [sessionActive, setSessionActive] = useState(false);
  const [messages, setMessages] = useState<Array<{ role: "user" | "agent"; text: string }>>([]);
  const [toolActivity, setToolActivity] = useState<ToolActivity[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [roomName, setRoomName] = useState<string | null>(null);
  const [sessionNote, setSessionNote] = useState("Ready to start.");
  const [remoteParticipantCount, setRemoteParticipantCount] = useState(0);

  const roomRef = useRef<Room | null>(null);
  const audioContainerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    return () => {
      void disconnectRoom();
    };
  }, []);

  function pushEvent(event: SessionEvent) {
    if (event.type === "user_transcript") {
      setMessages((prev) => [...prev, { role: "user", text: event.text }]);
      setSessionNote("Listening for the next turn.");
    } else if (event.type === "agent_response") {
      setMessages((prev) => [...prev, { role: "agent", text: event.text }]);
      setSessionNote("Agent responded.");
    } else if (event.type === "tool_call") {
      setToolActivity((prev) => [...prev, { id: event.turnId, name: event.name, args: event.args }]);
      setSessionNote(`Running ${event.name}.`);
    } else if (event.type === "tool_result") {
      setToolActivity((prev) => {
        const existing = prev.find((entry) => entry.id === event.turnId);
        if (!existing) {
          return [...prev, { id: event.turnId, name: event.name, result: event.result }];
        }
        return prev.map((entry) => (entry.id === event.turnId ? { ...entry, result: event.result } : entry));
      });
      setSessionNote(`${event.name} finished.`);
    } else if (event.type === "error") {
      setConnectionState("error");
      setError(`${event.scope}: ${event.message}`);
      setSessionNote("The session hit an error.");
    }
  }

  function attachRemoteAudio(track: RemoteTrack) {
    if (track.kind !== Track.Kind.Audio || !audioContainerRef.current) {
      return;
    }
    const element = track.attach();
    element.autoplay = true;
    audioContainerRef.current.appendChild(element);
  }

  function detachRemoteAudio(track: RemoteTrack) {
    track.detach().forEach((element) => element.remove());
  }

  async function startSession() {
    if (roomRef.current) {
      await disconnectRoom("Previous session closed.");
    }

    const livekitUrl = process.env.NEXT_PUBLIC_LIVEKIT_URL;
    if (!livekitUrl) {
      setConnectionState("error");
      setError("Missing NEXT_PUBLIC_LIVEKIT_URL in web/.env.local.");
      return;
    }

    const nextRoomName = roomNameForSession();
    setRoomName(nextRoomName);
    setMessages([]);
    setToolActivity([]);
    setError(null);
    setRemoteParticipantCount(0);
    setSessionActive(true);
    setConnectionState("connecting");
    setSessionNote("Requesting token and connecting to LiveKit.");

    const nextRoom = new Room();
    roomRef.current = nextRoom;

    nextRoom
      .on(RoomEvent.ConnectionStateChanged, (state) => {
        if (state === "connected") {
          setConnectionState("connected");
          setSessionNote("Connected. Waiting for the agent to join.");
        }
        if (state === "reconnecting" || state === "signalReconnecting") {
          setConnectionState("connecting");
          setSessionNote("Reconnecting to LiveKit.");
        }
        if (state === "disconnected") {
          setSessionActive(false);
          setConnectionState("disconnected");
          setSessionNote(messages.length > 0 ? "Session disconnected. Start a new one when you're ready." : "Disconnected from LiveKit.");
        }
      })
      .on(RoomEvent.ParticipantConnected, () => {
        setRemoteParticipantCount(nextRoom.remoteParticipants.size);
        setSessionNote("Agent participant joined the room.");
      })
      .on(RoomEvent.ParticipantDisconnected, () => {
        setRemoteParticipantCount(nextRoom.remoteParticipants.size);
        setSessionNote("A remote participant left the room.");
      })
      .on(RoomEvent.TrackSubscribed, (track) => {
        if (track.kind === Track.Kind.Audio) {
          attachRemoteAudio(track);
          setSessionNote("Receiving remote audio from the agent.");
        }
      })
      .on(RoomEvent.TrackUnsubscribed, (track) => {
        if (track.kind === Track.Kind.Audio) {
          detachRemoteAudio(track);
        }
      })
      .on(RoomEvent.DataReceived, (payload) => {
        try {
          const decoded = new TextDecoder().decode(payload);
          const parsed = JSON.parse(decoded) as SessionEvent;
          pushEvent(parsed);
        } catch (cause) {
          console.error("Failed to parse session event", cause);
        }
      });

    try {
      const response = await fetch("/api/token", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          roomName: nextRoomName,
          participantName: `customer-${Date.now()}`,
        }),
      });

      if (!response.ok) {
        const body = await response.text();
        throw new Error(`Token request failed (${response.status}): ${body}`);
      }

      const { token } = (await response.json()) as { token: string };
      await nextRoom.connect(livekitUrl, token);
      await nextRoom.startAudio();
      await nextRoom.localParticipant.setMicrophoneEnabled(true);

      setConnectionState("connected");
      setSessionNote("Microphone is live. Speak when you're ready.");
    } catch (cause) {
      console.error(cause);
      setSessionActive(false);
      setConnectionState("error");
      setError(cause instanceof Error ? cause.message : "Unknown connection error.");
      setSessionNote("Connection failed before the voice session could start.");
      await disconnectRoom("Session failed to start.");
    }
  }

  async function disconnectRoom(reason = "Session reset.") {
    const currentRoom = roomRef.current;
    roomRef.current = null;

    if (audioContainerRef.current) {
      audioContainerRef.current.innerHTML = "";
    }

    if (currentRoom) {
      try {
        await currentRoom.disconnect();
      } catch {
        // Best effort disconnect.
      }
    }

    setRemoteParticipantCount(0);
    setSessionActive(false);
    setConnectionState("disconnected");
    setSessionNote(reason);
  }

  const sessionLive = sessionActive && connectionState === "connected";

  return (
    <main
      style={{
        minHeight: "100vh",
        background:
          "radial-gradient(circle at top, rgba(229,72,77,0.16), transparent 30%), linear-gradient(180deg, #09090b, #111113)",
        padding: "32px 20px 48px",
      }}
    >
      <div style={{ margin: "0 auto", maxWidth: 1100, display: "grid", gap: 20 }}>
        <section
          style={{
            display: "grid",
            gap: 18,
            borderRadius: 24,
            border: "1px solid var(--border)",
            background: "rgba(17,17,19,0.86)",
            padding: 24,
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", gap: 16, flexWrap: "wrap", alignItems: "start" }}>
            <div style={{ maxWidth: 620 }}>
              <div style={{ fontSize: 12, letterSpacing: "0.12em", textTransform: "uppercase", color: "var(--muted)" }}>
                LiveKit Voice Agent
              </div>
              <h1 style={{ margin: "8px 0 10px", fontSize: "clamp(2.2rem, 5vw, 4rem)", lineHeight: 1, letterSpacing: "-0.04em" }}>
                Voice in, voice out,
                <br />
                tools visible.
              </h1>
              <p style={{ margin: 0, color: "var(--muted)", fontSize: 16, lineHeight: 1.7 }}>
                LiveKit handles the conversation. The UI just lets you start the room, talk to the agent, and watch its tool calls.
              </p>
            </div>
            <button
              type="button"
              onClick={() => void (sessionActive ? disconnectRoom("Session ended.") : startSession())}
              style={{
                borderRadius: 14,
                border: 0,
                background: roomRef.current ? "rgba(229,72,77,0.18)" : "var(--accent)",
                color: "#fff",
                padding: "14px 18px",
                fontSize: 15,
                fontWeight: 700,
                cursor: "pointer",
                minWidth: 160,
              }}
            >
              {sessionActive ? "End Session" : "Start Session"}
            </button>
          </div>

          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            {[
              `Status: ${connectionState}`,
              `Room: ${roomName ?? "not started"}`,
              `Participants: ${remoteParticipantCount}`,
              `Mic: ${sessionLive ? "live" : "off"}`,
            ].map((label) => (
              <span
                key={label}
                style={{
                  borderRadius: 999,
                  border: "1px solid var(--border)",
                  background: "rgba(255,255,255,0.03)",
                  padding: "8px 12px",
                  fontSize: 12,
                  color: "var(--muted)",
                }}
              >
                {label}
              </span>
            ))}
          </div>

          <div
            style={{
              borderRadius: 16,
              border: "1px solid rgba(229,72,77,0.18)",
              background: "rgba(229,72,77,0.06)",
              padding: 16,
              color: "var(--text)",
            }}
          >
            <div style={{ fontSize: 13, fontWeight: 600 }}>Session note</div>
            <div style={{ marginTop: 6, fontSize: 14, color: "var(--muted)" }}>{sessionNote}</div>
          </div>
        </section>

        <section style={{ display: "grid", gridTemplateColumns: "minmax(0, 1.5fr) minmax(320px, 1fr)", gap: 20 }}>
          <div
            style={{
              borderRadius: 24,
              border: "1px solid var(--border)",
              background: "rgba(17,17,19,0.86)",
              padding: 24,
              minHeight: 480,
              maxHeight: 480,
              overflowY: "auto",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "baseline", marginBottom: 16 }}>
              <h2 style={{ margin: 0, fontSize: 20 }}>Conversation</h2>
              <span style={{ fontSize: 12, color: "var(--muted)" }}>Voice-first, transcript-backed</span>
            </div>

            {messages.length === 0 ? (
              <div
                style={{
                  borderRadius: 18,
                  border: "1px dashed var(--border)",
                  padding: 18,
                  color: "var(--muted)",
                  lineHeight: 1.7,
                }}
              >
                Start the session and speak naturally. You’ll hear the agent in the room, and finalized user and agent turns will show up here.
              </div>
            ) : (
              <div style={{ display: "grid", gap: 14 }}>
                {messages.map((message, index) => (
                  <div
                    key={`${message.role}-${index}`}
                    style={{
                      justifySelf: message.role === "user" ? "end" : "start",
                      maxWidth: "85%",
                      borderRadius: 18,
                      border:
                        message.role === "user"
                          ? "1px solid rgba(229,72,77,0.18)"
                          : "1px solid rgba(255,255,255,0.08)",
                      background:
                        message.role === "user" ? "rgba(229,72,77,0.08)" : "rgba(255,255,255,0.03)",
                      padding: "14px 16px",
                    }}
                  >
                    <div style={{ fontSize: 11, textTransform: "uppercase", letterSpacing: "0.1em", color: "var(--muted)" }}>
                      {message.role === "user" ? "You" : "Agent"}
                    </div>
                    <div style={{ marginTop: 8, fontSize: 15, lineHeight: 1.7, color: "var(--text)" }}>{message.text}</div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div style={{ display: "grid", gap: 20 }}>
            <div
              style={{
                borderRadius: 24,
                border: "1px solid var(--border)",
                background: "rgba(17,17,19,0.86)",
                padding: 24,
              }}
            >
              <h2 style={{ margin: 0, fontSize: 20 }}>Tool Calls</h2>
              <div style={{ marginTop: 14, display: "grid", gap: 12 }}>
                {toolActivity.length === 0 ? (
                  <div style={{ color: "var(--muted)", lineHeight: 1.7 }}>
                    When the agent needs data, the tool request and result will appear here.
                  </div>
                ) : (
                  toolActivity.map((entry) => (
                    <div
                      key={entry.id}
                      style={{
                        borderRadius: 16,
                        border: "1px solid rgba(48,164,108,0.18)",
                        background: "rgba(48,164,108,0.05)",
                        overflow: "hidden",
                      }}
                    >
                      <div
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          gap: 12,
                          padding: "12px 14px",
                          borderBottom: "1px solid rgba(48,164,108,0.12)",
                        }}
                      >
                        <span style={{ fontSize: 14, fontWeight: 600, color: "rgba(93,208,144,0.95)" }}>{entry.name}</span>
                        <span style={{ fontSize: 12, color: "rgba(93,208,144,0.75)" }}>
                          {entry.result ? "complete" : "running"}
                        </span>
                      </div>
                      <pre
                        style={{
                          margin: 0,
                          padding: 14,
                          whiteSpace: "pre-wrap",
                          fontSize: 12,
                          lineHeight: 1.6,
                          color: "rgba(244,244,245,0.78)",
                          fontFamily: "ui-monospace, SFMono-Regular, monospace",
                        }}
                      >
                        {JSON.stringify(entry.result ? { args: entry.args, result: entry.result } : { args: entry.args }, null, 2)}
                      </pre>
                    </div>
                  ))
                )}
              </div>
            </div>

            <div
              style={{
                borderRadius: 24,
                border: "1px solid var(--border)",
                background: "rgba(17,17,19,0.86)",
                padding: 24,
              }}
            >
              <h2 style={{ margin: 0, fontSize: 20 }}>Try Asking</h2>
              <div style={{ marginTop: 14, display: "grid", gap: 10 }}>
                {SUGGESTIONS.map((label) => (
                  <div
                    key={label}
                    style={{
                      borderRadius: 14,
                      border: "1px solid var(--border)",
                      background: "rgba(255,255,255,0.03)",
                      padding: "12px 14px",
                      color: "var(--muted)",
                      lineHeight: 1.5,
                    }}
                  >
                    {label}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>

        {error && (
          <section
            style={{
              borderRadius: 18,
              border: "1px solid rgba(229,72,77,0.22)",
              background: "rgba(229,72,77,0.06)",
              padding: 18,
            }}
          >
            <div style={{ fontSize: 14, fontWeight: 700, color: "var(--accent)" }}>Session error</div>
            <div style={{ marginTop: 8, fontSize: 13, fontFamily: "ui-monospace, SFMono-Regular, monospace", color: "var(--text)" }}>
              {error}
            </div>
          </section>
        )}
      </div>

      <div ref={audioContainerRef} style={{ display: "none" }} />
    </main>
  );
}
