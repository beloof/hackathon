import { useState, useRef, useEffect } from "react"
import { DiaryEntry } from "../types"

interface Props {
  onSave: (entry: DiaryEntry) => void
  onClose: () => void
}

export default function ComposeModal({ onSave, onClose }: Props) {
  const [draft, setDraft] = useState("")
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => { textareaRef.current?.focus() }, [])

  const handleSave = () => {
    if (!draft.trim()) return
    onSave({ id: crypto.randomUUID(), text: draft.trim(), timestamp: Date.now() })
  }

  const date = new Date().toLocaleDateString("en-US", {
    month: "long", day: "numeric", year: "numeric",
  })

  return (
    <div
      onClick={onClose}
      style={{
        position: "fixed", inset: 0, zIndex: 200,
        display: "flex", alignItems: "center", justifyContent: "center",
        background: "rgba(1,6,16,0.75)",
      }}
    >
      <div
        onClick={e => e.stopPropagation()}
        style={{
          width: "min(680px, 85vw)",
          height: "min(560px, 80vh)",
          background: "rgba(4,10,24,0.95)",
          border: "1px solid rgba(100,160,255,0.18)",
          borderRadius: 8,
          padding: "28px 32px",
          boxShadow: "0 0 60px rgba(40,100,255,0.08), 0 16px 48px rgba(0,0,0,0.8)",
          animation: "fade-up 0.25s ease",
          display: "flex",
          flexDirection: "column",
        }}
      >
        <div style={{
          fontSize: 9, letterSpacing: "0.18em", textTransform: "uppercase",
          color: "rgba(120,170,255,0.45)", marginBottom: 16,
        }}>
          {date}
        </div>

        <textarea
          ref={textareaRef}
          value={draft}
          onChange={e => setDraft(e.target.value)}
          placeholder="Write something…"
          style={{
            flex: 1, background: "transparent", border: "none", outline: "none",
            color: "#cec8bd", fontFamily: "Georgia, serif", fontSize: 14,
            lineHeight: 1.9, resize: "none", width: "100%",
          }}
        />

        <div style={{ display: "flex", justifyContent: "flex-end", gap: 10, marginTop: 16 }}>
          <button
            onClick={onClose}
            style={{
              background: "transparent", border: "1px solid rgba(100,160,255,0.15)",
              color: "rgba(120,150,200,0.5)", borderRadius: 4,
              padding: "7px 18px", cursor: "pointer",
              fontSize: 9, letterSpacing: "0.18em", textTransform: "uppercase",
            }}
          >Cancel</button>
          <button
            onClick={handleSave}
            disabled={!draft.trim()}
            style={{
              background: "transparent", border: "1px solid rgba(100,160,255,0.3)",
              color: draft.trim() ? "rgba(160,210,255,0.8)" : "rgba(100,130,180,0.3)",
              borderRadius: 4, padding: "7px 18px",
              cursor: draft.trim() ? "pointer" : "default",
              fontSize: 9, letterSpacing: "0.18em", textTransform: "uppercase",
            }}
          >Save</button>
        </div>
      </div>
    </div>
  )
}
