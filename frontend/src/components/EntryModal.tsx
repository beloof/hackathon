import { DiaryEntry, DiaryMemory } from "../types"

interface Props {
  entry: DiaryEntry
  onClose: () => void
}

function MemoryCard({ memory }: { memory: DiaryMemory }) {
  return (
    <div style={{
      width: 90, flexShrink: 0,
      border: "1px solid rgba(100,160,255,0.15)",
      borderRadius: 4, overflow: "hidden",
      background: "rgba(4,10,24,0.4)",
    }}>
      {memory.memory_type === "photo" && memory.filename && (
        <img src={`/files/${memory.filename}`} alt=""
          style={{ width: "100%", height: 64, objectFit: "cover", display: "block" }} />
      )}
      {memory.memory_type === "audio" && (
        <div style={{ height: 64, display: "flex", alignItems: "center", justifyContent: "center" }}>
          <div className="audio-bars"><span /><span /><span /><span /><span /></div>
        </div>
      )}
      {memory.memory_type !== "photo" && memory.memory_type !== "audio" && (
        <p style={{
          margin: 0, padding: "6px 8px", height: 64, overflow: "hidden",
          fontFamily: "Georgia, serif", fontSize: 9,
          color: "rgba(200,215,240,0.7)", lineHeight: 1.6,
        }}>
          {memory.content.slice(0, 55)}{memory.content.length > 55 ? "…" : ""}
        </p>
      )}
    </div>
  )
}

export default function EntryModal({ entry, onClose }: Props) {
  const date = new Date(entry.timestamp).toLocaleDateString("en-US", {
    month: "long", day: "numeric", year: "numeric",
  })

  return (
    <div onClick={onClose} style={{
      position: "fixed", inset: 0, zIndex: 200,
      display: "flex", alignItems: "center", justifyContent: "center",
      background: "rgba(1,6,16,0.75)",
    }}>
      <div onClick={e => e.stopPropagation()} style={{
        width: "min(560px, 80vw)", maxHeight: "70vh", overflowY: "auto", scrollbarWidth: "none",
        background: "rgba(4,10,24,0.95)",
        border: "1px solid rgba(100,160,255,0.18)",
        borderRadius: 8, padding: "28px 32px",
        boxShadow: "0 0 60px rgba(40,100,255,0.08), 0 16px 48px rgba(0,0,0,0.8)",
        animation: "fade-up 0.25s ease",
      }}>
        <div style={{ fontSize: 9, letterSpacing: "0.18em", textTransform: "uppercase", color: "rgba(120,170,255,0.45)", marginBottom: 16 }}>
          {date}
        </div>

        {entry.paragraphs.map((p, i) => (
          <div key={i} style={{
            display: "flex", gap: 12,
            marginBottom: i < entry.paragraphs.length - 1 ? 20 : 0,
            paddingBottom: i < entry.paragraphs.length - 1 ? 20 : 0,
            borderBottom: i < entry.paragraphs.length - 1 ? "1px solid rgba(100,160,255,0.08)" : "none",
          }}>
            <p style={{ flex: 1, margin: 0, fontFamily: "Georgia, serif", fontSize: 14, lineHeight: 1.9, color: "#cec8bd", whiteSpace: "pre-wrap" }}>
              {p.text}
            </p>
            {p.memory && <MemoryCard memory={p.memory} />}
          </div>
        ))}
      </div>
    </div>
  )
}
