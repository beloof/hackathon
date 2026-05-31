import { useState, useRef } from "react"

interface Props {
  onClose: () => void
  onUploaded: (x: number, y: number, shouldRefit: boolean) => void
  onRebuild: () => void
}

const ACCEPTED = ".txt,.md,.jpg,.jpeg,.png,.webp,.mp3,.wav,.ogg,.m4a"

export default function MemoryUploadPanel({ onClose, onUploaded, onRebuild }: Props) {
  const [dragging, setDragging] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [rebuilding, setRebuilding] = useState(false)
  const [message, setMessage] = useState<{ text: string; ok: boolean } | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  const upload = async (file: File) => {
    setUploading(true)
    setMessage(null)
    const form = new FormData()
    form.append("file", file)
    try {
      const res = await fetch("/api/memories/upload", { method: "POST", body: form })
      if (!res.ok) {
        const err = await res.json()
        setMessage({ text: err.detail ?? "Upload failed", ok: false })
      } else {
        const data = await res.json()
        setMessage({ text: "Added to the sky.", ok: true })
        onUploaded(data.x, data.y, data.should_refit ?? false)
      }
    } catch {
      setMessage({ text: "Upload failed.", ok: false })
    } finally {
      setUploading(false)
    }
  }

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setDragging(false)
    const file = e.dataTransfer.files[0]
    if (file) upload(file)
  }

  return (
    <div
      onMouseLeave={onClose}
      style={{
        position: "fixed", left: 16, top: "50%",
        transform: "translateY(-50%)",
        width: "20vw", minWidth: 260, height: "80vh",
        background: "rgba(4,10,24,0.82)",
        border: "1px solid rgba(100,160,255,0.12)",
        borderRadius: 12,
        boxShadow: "0 0 60px rgba(20,60,180,0.12), 0 16px 48px rgba(0,0,0,0.6)",
        backdropFilter: "blur(12px)",
        animation: "slide-in-left 0.25s ease",
        zIndex: 150, display: "flex", flexDirection: "column",
        padding: "20px 18px",
      }}
    >
      <div style={{
        fontSize: 9, letterSpacing: "0.18em", textTransform: "uppercase",
        color: "rgba(120,170,255,0.5)", marginBottom: 24,
      }}>
        Add Memory
      </div>

      <div
        onDragEnter={() => setDragging(true)}
        onDragOver={e => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        onClick={() => !uploading && inputRef.current?.click()}
        style={{
          flex: 1,
          border: `1px dashed rgba(100,160,255,${dragging ? 0.5 : 0.2})`,
          borderRadius: 6,
          display: "flex", flexDirection: "column",
          alignItems: "center", justifyContent: "center",
          cursor: uploading ? "default" : "pointer",
          background: dragging ? "rgba(80,140,255,0.04)" : "transparent",
          transition: "border-color 0.2s, background 0.2s",
          gap: 10,
        }}
      >
        <div style={{ fontSize: 28, opacity: 0.25, lineHeight: 1 }}>+</div>

        <div style={{
          fontSize: 10, color: "rgba(160,180,220,0.45)",
          textAlign: "center", lineHeight: 1.7, letterSpacing: "0.06em",
        }}>
          {uploading ? "uploading…" : "drop a file or click"}
        </div>

        <div style={{
          fontSize: 9, color: "rgba(120,150,190,0.3)",
          textAlign: "center", lineHeight: 1.9,
        }}>
          txt · md · jpg · png · webp<br />mp3 · wav · ogg · m4a
        </div>

        {message && (
          <div style={{
            fontSize: 10, textAlign: "center",
            color: message.ok ? "rgba(120,200,160,0.8)" : "rgba(220,120,100,0.8)",
          }}>
            {message.text}
          </div>
        )}
      </div>

      <input
        ref={inputRef}
        type="file"
        accept={ACCEPTED}
        style={{ display: "none" }}
        onChange={e => { const f = e.target.files?.[0]; if (f) upload(f) }}
      />

      <button
        onClick={() => { if (!rebuilding) { setRebuilding(true); onRebuild() } }}
        style={{
          marginTop: 14,
          background: "transparent",
          border: "1px solid rgba(100,160,255,0.15)",
          borderRadius: 4, cursor: "pointer",
          color: "rgba(120,160,220,0.5)",
          fontSize: 8, letterSpacing: "0.16em", textTransform: "uppercase",
          padding: "6px 0", textAlign: "center", width: "100%",
          transition: "color 0.2s, border-color 0.2s",
        }}
        onMouseEnter={e => { e.currentTarget.style.color = "rgba(160,200,255,0.9)"; e.currentTarget.style.borderColor = "rgba(100,160,255,0.4)" }}
        onMouseLeave={e => { e.currentTarget.style.color = "rgba(120,160,220,0.5)"; e.currentTarget.style.borderColor = "rgba(100,160,255,0.15)" }}
      >
        {rebuilding ? "rebuilding…" : "rebuild constellation"}
      </button>
    </div>
  )
}
