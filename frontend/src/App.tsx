import { useEffect, useRef, useState, useCallback } from "react"
import skyBg from '../assets/background.png'
import DiaryPanel from "./components/DiaryPanel"
import MemoryUploadPanel from "./components/MemoryUploadPanel"
import EntryModal from "./components/EntryModal"
import ComposeModal from "./components/ComposeModal"
import { DiaryEntry } from "./types"

const STORAGE_KEY = "mc_diary_entries"
function loadEntries(): DiaryEntry[] {
  try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]") } catch { return [] }
}
function saveEntries(entries: DiaryEntry[]) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(entries))
}

interface Star {
  id: string
  x: number
  y: number
  title: string
  memory_type: string
  timestamp: number
  intensity: number
  connections: string[]
  cluster_id: number
}

interface MemoryDetail {
  full_text?: string
  file_url?: string | null
}

interface MeteorAnim {
  fromX: number
  fromY: number
  worldX: number
  worldY: number
  startTime: number
  phase: 'flying' | 'flashing'
  flashStart: number
}

const DEFAULT_ZOOM = 10
const MIN_TELESCOPE_ZOOM = 13
const TELESCOPE_ENTER_ZOOM = 30
const BUFFER = 1.5
const DEBOUNCE_MS = 200
const HOVER_DELAY_MS = 400
const HOVER_RADIUS_PX = 15
const PANEL_W = 300

export default function App() {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [stars, setStars] = useState<Star[]>([])
  const [camera, setCamera] = useState({ x: 0, y: 0 })
  const [zoom, setZoom] = useState(DEFAULT_ZOOM)
  const [size, setSize] = useState({ w: window.innerWidth, h: window.innerHeight })
  const [isDragging, setIsDragging] = useState(false)
  const [mode, setMode] = useState<'overview' | 'telescope'>('overview')
  const [hoveredStar, setHoveredStar] = useState<Star | null>(null)
  const [hoverDetail, setHoverDetail] = useState<MemoryDetail | null>(null)
  const [hoverPos, setHoverPos] = useState({ x: 0, y: 0 })
  const [showDiary, setShowDiary] = useState(false)
  const [showUpload, setShowUpload] = useState(false)
  const [selectedEntry, setSelectedEntry] = useState<DiaryEntry | null>(null)
  const [composing, setComposing] = useState(false)
  const [diaryEntries, setDiaryEntries] = useState<DiaryEntry[]>(loadEntries)

  const handleSaveEntry = (entry: DiaryEntry) => {
    const updated = [entry, ...diaryEntries]
    setDiaryEntries(updated)
    saveEntries(updated)
    setComposing(false)
  }
  const drag = useRef<{ sx: number; sy: number; cx: number; cy: number } | null>(null)
  const debounceTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const hoverTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const zoomRef = useRef(DEFAULT_ZOOM)
  const cameraRef = useRef({ x: 0, y: 0 })
  const modeRef = useRef<'overview' | 'telescope'>('overview')
  const starsRef = useRef<Star[]>([])
  const hoveredStarRef = useRef<Star | null>(null)
  const rafRef = useRef(0)
  const meteorRef = useRef<MeteorAnim | null>(null)
  const zoomAnimRef = useRef<{ from: number; to: number; startTime: number } | null>(null)

  zoomRef.current = zoom
  cameraRef.current = camera
  modeRef.current = mode
  starsRef.current = stars
  hoveredStarRef.current = hoveredStar

  // auto-play audio when an audio memory is shown, stop when it closes
  useEffect(() => {
    if (hoveredStar?.memory_type === "audio" && hoverDetail?.file_url) {
      audioRef.current = new Audio(hoverDetail.file_url)
      audioRef.current.play().catch(() => {})
    }
    return () => {
      if (audioRef.current) {
        audioRef.current.pause()
        audioRef.current = null
      }
    }
  }, [hoveredStar, hoverDetail])

  useEffect(() => {
    const onResize = () => setSize({ w: window.innerWidth, h: window.innerHeight })
    window.addEventListener("resize", onResize)
    return () => window.removeEventListener("resize", onResize)
  }, [])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const onWheel = (e: WheelEvent) => {
      if (modeRef.current !== 'telescope') return
      e.preventDefault()
      const factor = e.deltaY < 0 ? 1.1 : 0.9
      const prevZoom = zoomRef.current
      const newZoom = Math.max(MIN_TELESCOPE_ZOOM, Math.min(50, prevZoom * factor))
      const cam = cameraRef.current
      const rect = canvas.getBoundingClientRect()
      const mouseX = e.clientX - rect.left
      const mouseY = e.clientY - rect.top
      const worldX = (mouseX - canvas.width / 2) / prevZoom + cam.x
      const worldY = (mouseY - canvas.height / 2) / prevZoom + cam.y
      zoomRef.current = newZoom
      setZoom(newZoom)
      setCamera({
        x: worldX - (mouseX - canvas.width / 2) / newZoom,
        y: worldY - (mouseY - canvas.height / 2) / newZoom,
      })
    }
    canvas.addEventListener("wheel", onWheel, { passive: false })
    return () => canvas.removeEventListener("wheel", onWheel)
  }, [])

  const fetchStars = useCallback(async (cam: { x: number; y: number }) => {
    const z = zoomRef.current
    const hw = (size.w / 2 / z) * BUFFER
    const hh = (size.h / 2 / z) * BUFFER
    try {
      const res = await fetch("/api/viewport/visible-stars", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          x_min: cam.x - hw,
          x_max: cam.x + hw,
          y_min: cam.y - hh,
          y_max: cam.y + hh,
        }),
      })
      const data = await res.json()
      setStars(data.stars ?? [])
    } catch (err) {
      console.error("Failed to fetch stars:", err)
    }
  }, [size])

  useEffect(() => {
    if (debounceTimer.current) clearTimeout(debounceTimer.current)
    debounceTimer.current = setTimeout(() => fetchStars(camera), DEBOUNCE_MS)
    return () => { if (debounceTimer.current) clearTimeout(debounceTimer.current) }
  }, [camera, zoom, fetchStars])

  useEffect(() => {
    const canvas = canvasRef.current
    const ctx = canvas?.getContext("2d")
    if (!canvas || !ctx) return

    const draw = (t: number) => {
      if (zoomAnimRef.current) {
        const { from, to, startTime } = zoomAnimRef.current
        const progress = Math.min((t - startTime) / 420, 1)
        const ease = 1 - Math.pow(1 - progress, 3)
        zoomRef.current = from + (to - from) * ease
        if (progress >= 1) { zoomAnimRef.current = null; setZoom(to) }
      }

      const stars = starsRef.current
      const camera = cameraRef.current
      const zoom = zoomRef.current
      const mode = modeRef.current
      const hoveredStar = hoveredStarRef.current

      ctx.clearRect(0, 0, canvas.width, canvas.height)

      const starMap = new Map(stars.map(s => [s.id, s]))
      const drawnEdges = new Set<string>()

      for (const star of stars) {
        for (const connId of (star.connections ?? []).filter(Boolean)) {
          const edgeKey = [star.id, connId].sort().join("|")
          if (drawnEdges.has(edgeKey)) continue
          const other = starMap.get(connId)
          if (!other) continue
          drawnEdges.add(edgeKey)
          const sx1 = (star.x - camera.x) * zoom + canvas.width / 2
          const sy1 = (star.y - camera.y) * zoom + canvas.height / 2
          const sx2 = (other.x - camera.x) * zoom + canvas.width / 2
          const sy2 = (other.y - camera.y) * zoom + canvas.height / 2
          const strength = (star.intensity + other.intensity) / 2
          ctx.beginPath()
          ctx.moveTo(sx1, sy1)
          ctx.lineTo(sx2, sy2)
          ctx.strokeStyle = `rgba(160, 195, 255, ${strength * (mode === 'telescope' ? 0.6 : 0.15)})`
          ctx.lineWidth = 1.2
          ctx.stroke()
        }
      }

      for (const star of stars) {
        const sx = (star.x - camera.x) * zoom + canvas.width / 2
        const sy = (star.y - camera.y) * zoom + canvas.height / 2
        const isHovered = hoveredStar?.id === star.id
        const isHub = star.connections.length >= 3
        const dimFactor = star.cluster_id === -1 ? 0.45 : 1.0
        const phase = (star.id.charCodeAt(0) + star.id.charCodeAt(4)) * 0.05
        const pulse = isHub ? 1 + 0.18 * Math.sin(t * 0.0018 + phase) : 1
        const r = Math.max(1.5, star.intensity * (mode === 'telescope' ? 3 : 2)) * (isHovered ? 1.6 : 1) * pulse * (isHub ? 1.5 : 1)
        const alpha = Math.min(1, (0.4 + star.intensity * 0.6) * dimFactor * (mode === 'telescope' ? 1.0 : 0.45) * (isHub ? 2.2 : 1))

        const glowR = r * (isHovered ? 4 : isHub ? 4 : 5)
        const glow = ctx.createRadialGradient(sx, sy, 0, sx, sy, glowR)
        glow.addColorStop(0, `rgba(180, 210, 255, ${alpha * (isHovered ? 0.5 : isHub ? 0.4 : 0.25)})`)
        glow.addColorStop(1, "rgba(0,0,0,0)")
        ctx.beginPath()
        ctx.arc(sx, sy, glowR, 0, Math.PI * 2)
        ctx.fillStyle = glow
        ctx.fill()

        if (isHub) {
          const rotation = t * 0.00025 + phase
          const outerR = r * 1.5
          const innerR = outerR * 0.32
          ctx.beginPath()
          for (let i = 0; i < 8; i++) {
            const angle = (i * Math.PI / 4) + rotation
            const rad = i % 2 === 0 ? outerR : innerR
            const px = sx + rad * Math.cos(angle)
            const py = sy + rad * Math.sin(angle)
            i === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py)
          }
          ctx.closePath()
          ctx.fillStyle = `rgba(220, 235, 255, ${alpha})`
          ctx.fill()
        } else {
          ctx.beginPath()
          ctx.arc(sx, sy, r, 0, Math.PI * 2)
          ctx.fillStyle = `rgba(220, 235, 255, ${alpha})`
          ctx.fill()
        }
      }

      if (mode === 'telescope') {
        const cx = canvas.width / 2
        const cy = canvas.height / 2
        const r = Math.min(canvas.width, canvas.height) * 0.42
        ctx.save()
        ctx.fillStyle = 'rgba(2, 4, 12, 0.97)'
        ctx.beginPath()
        ctx.rect(0, 0, canvas.width, canvas.height)
        ctx.arc(cx, cy, r, 0, Math.PI * 2, true)
        ctx.fill()
        const fade = ctx.createRadialGradient(cx, cy, r * 0.72, cx, cy, r)
        fade.addColorStop(0, 'rgba(0,0,0,0)')
        fade.addColorStop(1, 'rgba(2,4,12,0.88)')
        ctx.fillStyle = fade
        ctx.beginPath()
        ctx.arc(cx, cy, r, 0, Math.PI * 2)
        ctx.fill()
        ctx.restore()
      }

      // meteor animation
      const meteor = meteorRef.current
      if (meteor) {
        const targetSX = (meteor.worldX - camera.x) * zoom + canvas.width / 2
        const targetSY = (meteor.worldY - camera.y) * zoom + canvas.height / 2

        if (meteor.phase === 'flying') {
          const progress = Math.min((t - meteor.startTime) / 1400, 1)
          const ease = progress * progress
          const cx = meteor.fromX + (targetSX - meteor.fromX) * ease
          const cy = meteor.fromY + (targetSY - meteor.fromY) * ease
          const dx = targetSX - meteor.fromX
          const dy = targetSY - meteor.fromY
          const len = Math.hypot(dx, dy) || 1
          const trailLen = 50
          const grad = ctx.createLinearGradient(cx - (dx / len) * trailLen, cy - (dy / len) * trailLen, cx, cy)
          grad.addColorStop(0, 'rgba(180,220,255,0)')
          grad.addColorStop(1, 'rgba(220,240,255,0.9)')
          ctx.beginPath()
          ctx.moveTo(cx - (dx / len) * trailLen, cy - (dy / len) * trailLen)
          ctx.lineTo(cx, cy)
          ctx.strokeStyle = grad
          ctx.lineWidth = 1.5
          ctx.stroke()
          ctx.beginPath()
          ctx.arc(cx, cy, 2.5, 0, Math.PI * 2)
          ctx.fillStyle = 'rgba(235,248,255,0.95)'
          ctx.fill()
          if (progress >= 1) { meteor.phase = 'flashing'; meteor.flashStart = t }
        } else {
          const ft = Math.min((t - meteor.flashStart) / 1000, 1)
          const scale = ft < 0.25 ? ft / 0.25 : 1 - (ft - 0.25) / 0.75
          const alpha = Math.min(1, ft < 0.15 ? ft / 0.15 : 1 - (ft - 0.15) / 0.85)
          const outerR = 20 * scale
          const innerR = outerR * 0.32
          const rotation = t * 0.003
          const glow = ctx.createRadialGradient(targetSX, targetSY, 0, targetSX, targetSY, outerR * 4)
          glow.addColorStop(0, `rgba(180,215,255,${alpha * 0.45})`)
          glow.addColorStop(1, 'rgba(0,0,0,0)')
          ctx.beginPath()
          ctx.arc(targetSX, targetSY, outerR * 4, 0, Math.PI * 2)
          ctx.fillStyle = glow
          ctx.fill()
          ctx.beginPath()
          for (let i = 0; i < 8; i++) {
            const angle = (i * Math.PI / 4) + rotation
            const rad = i % 2 === 0 ? outerR : innerR
            i === 0
              ? ctx.moveTo(targetSX + rad * Math.cos(angle), targetSY + rad * Math.sin(angle))
              : ctx.lineTo(targetSX + rad * Math.cos(angle), targetSY + rad * Math.sin(angle))
          }
          ctx.closePath()
          ctx.fillStyle = `rgba(225,240,255,${alpha})`
          ctx.fill()
          if (ft >= 1) meteorRef.current = null
        }
      }

      rafRef.current = requestAnimationFrame(draw)
    }

    rafRef.current = requestAnimationFrame(draw)
    return () => cancelAnimationFrame(rafRef.current)
  }, [])

  const clearHover = () => {
    if (hoverTimer.current) clearTimeout(hoverTimer.current)
    setHoveredStar(null)
    setHoverDetail(null)
  }

  const onContextMenu = (e: React.MouseEvent) => {
    e.preventDefault()
    if (mode === 'overview') {
      setMode('telescope')
      setShowDiary(false)
      setShowUpload(false)
      zoomAnimRef.current = { from: zoomRef.current, to: TELESCOPE_ENTER_ZOOM, startTime: performance.now() }
    } else {
      setMode('overview')
      setCamera({ x: 0, y: 0 })
      zoomAnimRef.current = { from: zoomRef.current, to: DEFAULT_ZOOM, startTime: performance.now() }
    }
  }

  const onMouseDown = (e: React.MouseEvent) => {
    if (mode !== 'telescope') return
    clearHover()
    drag.current = { sx: e.clientX, sy: e.clientY, cx: camera.x, cy: camera.y }
    setIsDragging(true)
  }

  const onMouseMove = (e: React.MouseEvent) => {
    if (mode !== 'telescope') return
    if (drag.current) {
      setCamera({
        x: drag.current.cx - (e.clientX - drag.current.sx) / zoom,
        y: drag.current.cy - (e.clientY - drag.current.sy) / zoom,
      })
      return
    }

    // any movement cancels the current hover
    if (hoverTimer.current) clearTimeout(hoverTimer.current)
    if (hoveredStar) {
      setHoveredStar(null)
      setHoverDetail(null)
    }

    const canvas = canvasRef.current
    if (!canvas) return
    const rect = canvas.getBoundingClientRect()
    const mx = e.clientX - rect.left
    const my = e.clientY - rect.top

    let nearest: Star | null = null
    let nearestDist = Infinity
    for (const star of stars) {
      const sx = (star.x - camera.x) * zoom + canvas.width / 2
      const sy = (star.y - camera.y) * zoom + canvas.height / 2
      const d = Math.hypot(mx - sx, my - sy)
      if (d < nearestDist) { nearestDist = d; nearest = star }
    }

    if (nearest && nearestDist < HOVER_RADIUS_PX) {
      const captured = nearest
      const cx = e.clientX
      const cy = e.clientY
      hoverTimer.current = setTimeout(async () => {
        setHoveredStar(captured)
        setHoverPos({ x: cx, y: cy })
        try {
          const res = await fetch(`/api/memories/${captured.id}`)
          const data = await res.json()
          setHoverDetail({ full_text: data.full_text, file_url: data.file_url })
        } catch {}
      }, HOVER_DELAY_MS)
    }
  }

  const onMouseUp = () => {
    if (mode !== 'telescope') return
    drag.current = null
    setIsDragging(false)
  }

  const renderContent = (star: Star, detail: MemoryDetail) => {
    switch (star.memory_type) {
      case "photo":
        return (
          <img
            src={detail.file_url ?? ""}
            alt={star.title}
            style={{
              width: "100%",
              borderRadius: 3,
              boxShadow: "0 0 0 1px rgba(140,200,255,0.5), 0 0 20px rgba(80,160,255,0.35)",
            }}
          />
        )
      case "audio":
        return (
          <div className="audio-bars">
            <span /><span /><span /><span /><span />
          </div>
        )
      case "video":
        return (
          <video
            src={detail.file_url ?? ""}
            autoPlay
            muted
            style={{
              width: "100%",
              borderRadius: 3,
              boxShadow: "0 0 0 1px rgba(140,200,255,0.5)",
            }}
          />
        )
      default: {
        const text = detail.full_text ?? ""
        return (
          <p style={{
            fontFamily: "Georgia, serif",
            fontSize: 13,
            lineHeight: 1.75,
            color: "#cec8bd",
            margin: 0,
            whiteSpace: "pre-wrap",
          }}>
            {text.length > 420 ? text.slice(0, 420) + "…" : text}
          </p>
        )
      }
    }
  }

  const refreshStars = useCallback(() => fetchStars(cameraRef.current), [fetchStars])

  const handleUploaded = useCallback((worldX: number, worldY: number) => {
    const canvas = canvasRef.current
    if (!canvas) return
    const fromX = canvas.width * (0.5 + Math.random() * 0.6)
    const fromY = -60 - Math.random() * 80
    meteorRef.current = { fromX, fromY, worldX, worldY, startTime: performance.now(), phase: 'flying', flashStart: 0 }
    refreshStars()
  }, [refreshStars])

  const panelLeft = Math.min(hoverPos.x + 20, size.w - PANEL_W - 12)
  const panelTop = Math.max(12, Math.min(hoverPos.y - 60, size.h - 320))

  return (
    <>
      <div className={`sky-bg${mode === 'telescope' ? ' telescope-mode' : ''}`} style={{ backgroundImage: `url(${skyBg})` }} />

      {/* Edge trigger zones */}
      <div style={{ position: "fixed", left: 0, top: 0, width: 50, height: "100%", zIndex: 100 }} onMouseEnter={() => { if (mode === 'overview') setShowUpload(true) }} onDragEnter={() => { if (mode === 'overview') setShowUpload(true) }} />
      <div style={{ position: "fixed", right: 0, top: 0, width: 50, height: "100%", zIndex: 100 }} onMouseEnter={() => { if (mode === 'overview') setShowDiary(true) }} />

      <canvas
        ref={canvasRef}
        width={size.w}
        height={size.h}
        style={{ display: "block", cursor: mode === 'telescope' ? (isDragging ? 'grabbing' : 'grab') : 'default' }}
        onContextMenu={onContextMenu}
        onMouseDown={onMouseDown}
        onMouseMove={onMouseMove}
        onMouseUp={onMouseUp}
        onMouseLeave={() => { clearHover(); onMouseUp() }}
      />
      {mode === 'overview' && showUpload && <MemoryUploadPanel onClose={() => setShowUpload(false)} onUploaded={handleUploaded} />}
      {mode === 'overview' && showDiary  && <DiaryPanel onClose={() => setShowDiary(false)} onOpenEntry={setSelectedEntry} onCompose={() => setComposing(true)} entries={diaryEntries} />}
      {composing && <ComposeModal onSave={handleSaveEntry} onClose={() => setComposing(false)} />}
      {selectedEntry && <EntryModal entry={selectedEntry} onClose={() => setSelectedEntry(null)} />}

      {hoveredStar && mode === 'telescope' && (
        <div style={{
          position: "fixed",
          left: panelLeft,
          top: panelTop,
          width: PANEL_W,
          background: "rgba(4, 10, 24, 0.60)",
          border: "1px solid rgba(100, 160, 255, 0.2)",
          borderRadius: 6,
          boxShadow: "0 0 40px rgba(40, 100, 255, 0.1), 0 8px 32px rgba(0,0,0,0.7)",
          padding: "14px 16px",
          pointerEvents: "none",
          zIndex: 100,
        }}>
          <div style={{
            fontSize: 9,
            letterSpacing: "0.18em",
            textTransform: "uppercase",
            color: "rgba(120, 170, 255, 0.6)",
            marginBottom: 5,
          }}>
            {hoveredStar.memory_type}
          </div>
          <div style={{
            fontSize: 13,
            fontWeight: 600,
            color: "#c8d8ff",
            marginBottom: 11,
            letterSpacing: "0.03em",
          }}>
            {hoveredStar.title.replace(/\.[^.]+$/, "").replace(/[-_]/g, " ")}
          </div>
          {hoverDetail
            ? renderContent(hoveredStar, hoverDetail)
            : <div style={{ fontSize: 11, opacity: 0.35, color: "#aac" }}>loading…</div>
          }
        </div>
      )}
    </>
  )
}
