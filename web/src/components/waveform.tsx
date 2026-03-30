type WaveformProps = {
  active: boolean;
};

export function Waveform({ active }: WaveformProps) {
  return (
    <div style={{ display: "flex", gap: 8, alignItems: "end", height: 28 }}>
      {[8, 18, 12, 24, 10, 20].map((height, index) => (
        <div
          key={index}
          style={{
            width: 8,
            height: active ? height : 6,
            borderRadius: 999,
            background: active ? "var(--accent)" : "rgba(255,255,255,0.12)",
            transition: "height 180ms ease",
          }}
        />
      ))}
    </div>
  );
}
