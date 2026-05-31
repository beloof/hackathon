import { useState, useRef, useEffect } from "react"
import { DiaryEntry, DiaryParagraph, DiaryMemory } from "../types"

interface SearchMatch {
  id: string
  memory_type: string
  filename: string | null
  content: string
  similarity: number
  x: number
  y: number
}

interface Props {
  onSave: (entry: DiaryEntry) => void
  onClose: () => void
  onSearchResult: (result: { position: { x: number; y: number }; matches: SearchMatch[] } | null) => void
}

function MemoryCard({ memory, size = "sm" }: { memory: DiaryMemory; size?: "sm" | "xs" }) {
  const w = size === "xs" ? 70 : 90
  const h = size === "xs" ? 48 : 64
  return (
    <div style={{
      width: w, flexShrink: 0,
      border: "1px solid rgba(100,160,255,0.15)",
      borderRadius: 4, overflow: "hidden",
      background: "rgba(4,10,24,0.4)",
    }}>
      {memory.memory_type === "photo" && memory.filename && (
        <img src={`/files/${memory.filename}`} alt=""
          style={{ width: "100%", height: h, objectFit: "cover", display: "block" }} />
      )}
      {memory.memory_type === "audio" && (
        <div style={{ height: h, display: "flex", alignItems: "center", justifyContent: "center" }}>
          <div className="audio-bars"><span /><span /><span /><span /><span /></div>
        </div>
      )}
      {memory.memory_type !== "photo" && memory.memory_type !== "audio" && (
        <p style={{
          margin: 0, padding: "6px 8px", height: h, overflow: "hidden",
          fontFamily: "Georgia, serif", fontSize: 9,
          color: "rgba(200,215,240,0.7)", lineHeight: 1.6,
        }}>
          {memory.content.slice(0, 55)}{memory.content.length > 55 ? "…" : ""}
        </p>
      )}
    </div>
  )
}

export default function ComposeModal({ onSave, onClose, onSearchResult }: Props) {
  const [draft, setDraft] = useState("")
  const [paragraphs, setParagraphs] = useState<DiaryParagraph[]>([])
  const [matches, setMatches] = useState<SearchMatch[]>([])
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const searchTimer = useRef<ReturnType<typeof setTimeout> | null>(null)

  useEffect(() => { textareaRef.current?.focus() }, [])

  useEffect(() => {
    if (searchTimer.current) clearTimeout(searchTimer.current)
    if (draft.trim().length < 20) { onSearchResult(null); setMatches([]); return }
    searchTimer.current = setTimeout(async () => {
      try {
        const res = await fetch("/api/diary/search", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text: draft.trim() }),
        })
        const data = await res.json()
        setMatches(data.matches ?? [])
        onSearchResult(data)
      } catch { onSearchResult(null); setMatches([]) }
    }, 1500)
    return () => { if (searchTimer.current) clearTimeout(searchTimer.current) }
  }, [draft])

  const commitParagraph = () => {
    if (!draft.trim()) return
    const memory: DiaryMemory | null = matches[0]
      ? { id: matches[0].id, memory_type: matches[0].memory_type, filename: matches[0].filename, content: matches[0].content }
      : null
    setParagraphs(prev => [...prev, { text: draft.trim(), memory }])
    setDraft("")
    setMatches([])
    onSearchResult(null)
    setTimeout(() => textareaRef.current?.focus(), 0)
  }

  const handleSave = () => {
    if (!draft.trim() && paragraphs.length === 0) return
    const lastMemory: DiaryMemory | null = matches[0]
      ? { id: matches[0].id, memory_type: matches[0].memory_type, filename: matches[0].filename, content: matches[0].content }
      : null
    const allParagraphs: DiaryParagraph[] = draft.trim()
      ? [...paragraphs, { text: draft.trim(), memory: lastMemory }]
      : paragraphs
    onSave({ id: crypto.randomUUID(), timestamp: Date.now(), paragraphs: allParagraphs })
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault()
      commitParagraph()
    }
  }

  const date = new Date().toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" })
  const canSave = draft.trim().length > 0 || paragraphs.length > 0

  return (
    <div onClick={onClose} style={{
      position: "fixed", inset: 0, zIndex: 200,
      display: "flex", alignItems: "center", justifyContent: "center",
      background: "rgba(1,6,16,0.2)",
    }}>
      <div onClick={e => e.stopPropagation()} style={{
        width: "min(680px, 85vw)",
        height: "min(560px, 80vh)",
        background: "rgba(4,10,24,0.25)",
        backdropFilter: "blur(4px)",
        border: "1px solid rgba(100,160,255,0.18)",
        borderRadius: 8,
        padding: "28px 32px",
        boxShadow: "0 0 60px rgba(40,100,255,0.08), 0 16px 48px rgba(0,0,0,0.8)",
        animation: "fade-up 0.25s ease",
        display: "flex", flexDirection: "column",
      }}>
        <div style={{ fontSize: 9, letterSpacing: "0.18em", textTransform: "uppercase", color: "rgba(120,170,255,0.45)", marginBottom: 16 }}>
          {date}
        </div>

        {/* committed paragraphs */}
        <div style={{ flex: 1, overflowY: "auto", scrollbarWidth: "none" }}>
          {paragraphs.map((p, i) => (
            <div key={i} style={{
              display: "flex", gap: 12, marginBottom: 16,
              paddingBottom: 16, borderBottom: "1px solid rgba(100,160,255,0.08)",
            }}>
              <p style={{
                flex: 1, margin: 0,
                fontFamily: "Georgia, serif", fontSize: 14,
                color: "#cec8bd", lineHeight: 1.9,
              }}>
                {p.text}
              </p>
              {p.memory && <MemoryCard memory={p.memory} />}
            </div>
          ))}

          {/* current draft textarea */}
          <textarea
            ref={textareaRef}
            value={draft}
            onChange={e => setDraft(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={paragraphs.length === 0 ? "Write something…" : "Keep writing… (Enter to commit, Shift+Enter for newline)"}
            style={{
              width: "100%", minHeight: 80,
              background: "transparent", border: "none", outline: "none",
              color: "#cec8bd", fontFamily: "Georgia, serif", fontSize: 14,
              lineHeight: 1.9, resize: "none",
            }}
          />
        </div>

        <div style={{ display: "flex", justifyContent: "flex-end", gap: 10, marginTop: 16 }}>
          <button onClick={onClose} style={{
            background: "transparent", border: "1px solid rgba(100,160,255,0.15)",
            color: "rgba(120,150,200,0.5)", borderRadius: 4,
            padding: "7px 18px", cursor: "pointer",
            fontSize: 9, letterSpacing: "0.18em", textTransform: "uppercase",
          }}>Cancel</button>
          <button onClick={handleSave} disabled={!canSave} style={{
            background: "transparent", border: "1px solid rgba(100,160,255,0.3)",
            color: canSave ? "rgba(160,210,255,0.8)" : "rgba(100,130,180,0.3)",
            borderRadius: 4, padding: "7px 18px",
            cursor: canSave ? "pointer" : "default",
            fontSize: 9, letterSpacing: "0.18em", textTransform: "uppercase",
          }}>Save</button>
        </div>
      </div>
    </div>
  )
}
