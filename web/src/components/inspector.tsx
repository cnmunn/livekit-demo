type InspectorProps = {
  rootSpanId: string | null;
  roomName: string | null;
  sessionStatus: string;
  recentEvents: Array<{ type: string }>;
};

export function Inspector({ rootSpanId, roomName, sessionStatus, recentEvents }: InspectorProps) {
  return (
    <aside
      style={{
        display: "flex",
        height: "100%",
        flexDirection: "column",
        borderLeft: "1px solid var(--border)",
        background: "rgba(9, 9, 11, 0.8)",
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 10,
          borderBottom: "1px solid var(--border)",
          padding: "14px 16px",
        }}
      >
        <span
          style={{
            width: 8,
            height: 8,
            borderRadius: 999,
            background: sessionStatus === "listening" || sessionStatus === "agent-speaking" ? "var(--accent)" : "rgba(255,255,255,0.24)",
          }}
        />
        <span style={{ fontSize: 11, fontWeight: 600, letterSpacing: "0.16em", textTransform: "uppercase", color: "rgba(244,244,245,0.72)" }}>
          Agent Inspector
        </span>
      </div>

      <div style={{ padding: 16, display: "grid", gap: 24 }}>
        <section>
          <h3 style={{ margin: "0 0 10px", fontSize: 10, fontWeight: 600, letterSpacing: "0.1em", textTransform: "uppercase", color: "rgba(161,161,170,0.72)" }}>
            Trace
          </h3>
          <div
            style={{
              borderRadius: 12,
              border: "1px solid var(--border)",
              background: "rgba(17,17,19,0.8)",
              padding: 14,
            }}
          >
            <div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 4 }}>Room</div>
            <div style={{ fontSize: 13, color: "var(--text)", marginBottom: 12 }}>{roomName ?? "Not connected"}</div>
            <div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 4 }}>Root span</div>
            <div style={{ fontSize: 12, color: "rgba(244,244,245,0.8)", fontFamily: "ui-monospace, SFMono-Regular, monospace", lineHeight: 1.5 }}>
              {rootSpanId ?? "Waiting for session_started"}
            </div>
          </div>
        </section>

        <section>
          <h3 style={{ margin: "0 0 10px", fontSize: 10, fontWeight: 600, letterSpacing: "0.1em", textTransform: "uppercase", color: "rgba(161,161,170,0.72)" }}>
            Session
          </h3>
          <div
            style={{
              borderRadius: 12,
              border: "1px solid var(--border)",
              background: "rgba(17,17,19,0.8)",
              padding: 14,
              display: "grid",
              gap: 10,
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
              <span style={{ fontSize: 12, color: "var(--muted)" }}>State</span>
              <span style={{ fontSize: 11, fontWeight: 600, color: sessionStatus === "error" ? "var(--accent)" : "var(--text)", textTransform: "uppercase", letterSpacing: "0.08em" }}>
                {sessionStatus}
              </span>
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
              <span style={{ fontSize: 12, color: "var(--muted)" }}>Recent events</span>
              <span style={{ fontSize: 12, color: "var(--text)" }}>{recentEvents.length}</span>
            </div>
          </div>
        </section>

        <section>
          <h3 style={{ margin: "0 0 10px", fontSize: 10, fontWeight: 600, letterSpacing: "0.1em", textTransform: "uppercase", color: "rgba(161,161,170,0.72)" }}>
            Activity
          </h3>
          <div style={{ display: "grid", gap: 8 }}>
            {recentEvents.length === 0 ? (
              <p style={{ margin: 0, fontSize: 12, color: "rgba(161,161,170,0.72)", fontStyle: "italic" }}>
                No session activity yet.
              </p>
            ) : (
              recentEvents.map((event, index) => (
                <div
                  key={`${event.type}-${index}`}
                  style={{
                    borderRadius: 12,
                    border: "1px solid var(--border)",
                    background: "rgba(17,17,19,0.55)",
                    padding: "10px 12px",
                    display: "flex",
                    alignItems: "center",
                    gap: 10,
                  }}
                >
                  <span
                    style={{
                      width: 8,
                      height: 8,
                      borderRadius: 999,
                      background: event.type === "tool_result" || event.type === "session_ended" ? "var(--success)" : "rgba(229,72,77,0.88)",
                      flexShrink: 0,
                    }}
                  />
                  <span style={{ fontSize: 12, color: "rgba(244,244,245,0.84)" }}>{event.type}</span>
                </div>
              ))
            )}
          </div>
        </section>
      </div>
    </aside>
  );
}
