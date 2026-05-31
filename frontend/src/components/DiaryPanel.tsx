import { useState } from "react"
import { DiaryEntry } from "../types"

interface Props {
  onClose: () => void
  onOpenEntry: (entry: DiaryEntry) => void
  onCompose: () => void
  onDelete: (id: string) => void
  entries: DiaryEntry[]
}

export default function DiaryPanel({ onClose, onOpenEntry, onCompose, onDelete, entries }: Props) {
  return (
    <div
      onMouseLeave={onClose}
      style={{
        position: "fixed", right: 16, top: "50%",
        transform: "translateY(-50%)",
        width: "20vw", minWidth: 260, height: "80vh",
        background: "rgba(4,10,24,0.82)",
        border: "1px solid rgba(100,160,255,0.12)",
        borderRadius: 12,
        boxShadow: "0 0 60px rgba(20,60,180,0.12), 0 16px 48px rgba(0,0,0,0.6)",
        backdropFilter: "blur(12px)",
        animation: "slide-in-right 0.25s ease",
        zIndex: 150, display: "flex", flexDirection: "column",
        padding: "20px 18px",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 18 }}>
        <span style={{ fontSize: 9, letterSpacing: "0.18em", textTransform: "uppercase", color: "rgba(120,170,255,0.5)" }}>
          Diary
        </span>
        <button
          onClick={onCompose}
          style={{
            background: "none", border: "1px solid rgba(100,160,255,0.3)",
            color: "rgba(160,210,255,0.7)", borderRadius: 3,
            width: 22, height: 22, cursor: "pointer", fontSize: 14,
            display: "flex", alignItems: "center", justifyContent: "center",
          }}
        >+</button>
      </div>

      <div style={{ overflowY: "auto", flex: 1, display: "flex", flexDirection: "column", gap: 2 }}>
        {entries.length === 0 && (
          <span style={{ fontSize: 11, color: "rgba(160,170,200,0.3)", marginTop: 8 }}>No entries yet.</span>
        )}
        {entries.map(entry => (
          <div
            key={entry.id}
            onClick={() => onOpenEntry(entry)}
            style={{ padding: "10px 12px", borderRadius: 4, cursor: "pointer", display: "flex", alignItems: "center", gap: 8 }}
            onMouseEnter={e => (e.currentTarget.style.background = "rgba(100,160,255,0.07)")}
            onMouseLeave={e => (e.currentTarget.style.background = "transparent")}
          >
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ fontSize: 12, color: "#c8d0e8", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                {(entry.paragraphs[0]?.text ?? "").split("\n")[0].slice(0, 60)}
              </div>
              <div style={{ fontSize: 9, color: "rgba(120,150,200,0.4)", marginTop: 3, letterSpacing: "0.08em" }}>
                {new Date(entry.timestamp).toLocaleDateString("en-US", { month: "short", day: "numeric" })}
              </div>
            </div>
            <button
              onClick={e => { e.stopPropagation(); onDelete(entry.id) }}
              style={{
                background: "none", border: "none", cursor: "pointer", padding: "2px 4px",
                color: "rgba(200,120,100,0.3)", fontSize: 14, lineHeight: 1, flexShrink: 0,
                transition: "color 0.2s",
              }}
              onMouseEnter={e => (e.currentTarget.style.color = "rgba(220,80,60,0.85)")}
              onMouseLeave={e => (e.currentTarget.style.color = "rgba(200,120,100,0.3)")}
            >×</button>
          </div>
        ))}
      </div>
    </div>
  )
}
