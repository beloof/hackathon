import { DiaryEntry } from "../types"

interface Props {
  entry: DiaryEntry
  onClose: () => void
}

export default function EntryModal({ entry, onClose }: Props) {
  const date = new Date(entry.timestamp).toLocaleDateString("en-US", {
    month: "long", day: "numeric", year: "numeric",
  })

  return (
    <div
      onClick={onClose}
      style={{
        position: "fixed", inset: 0, zIndex: 200,
        display: "flex", alignItems: "center", justifyContent: "center",
        background: "rgba(1, 6, 16, 0.75)",
      }}
    >
      <div
        onClick={e => e.stopPropagation()}
        style={{
          width: "min(560px, 80vw)",
          maxHeight: "70vh",
          overflowY: "auto",
          background: "rgba(4, 10, 24, 0.95)",
          border: "1px solid rgba(100, 160, 255, 0.18)",
          borderRadius: 8,
          padding: "28px 32px",
          boxShadow: "0 0 60px rgba(40,100,255,0.08), 0 16px 48px rgba(0,0,0,0.8)",
          animation: "fade-up 0.25s ease",
        }}
      >
        <div style={{
          fontSize: 9, letterSpacing: "0.18em", textTransform: "uppercase",
          color: "rgba(120,170,255,0.45)", marginBottom: 16,
        }}>
          {date}
        </div>
        <p style={{
          fontFamily: "Georgia, serif", fontSize: 14, lineHeight: 1.9,
          color: "#cec8bd", margin: 0, whiteSpace: "pre-wrap",
        }}>
          {entry.text}
        </p>
      </div>
    </div>
  )
}
