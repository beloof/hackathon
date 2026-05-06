import { useEffect, useRef, useState, useCallback } from "react"

interface Star {
  id: string
  x: number
  y: number
  title: string
  memory_type: string
  timestamp: number
  intensity: number
  connections: string[]
}

const ZOOM = 8         // pixels per world unit
const BUFFER = 1.5     // fetch 1.5× the visible area on each side
const DEBOUNCE_MS = 200

export default function App() {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [stars, setStars] = useState<Star[]>([])
  const [camera, setCamera] = useState({ x: 0, y: 0 })
  const [size, setSize] = useState({ w: window.innerWidth, h: window.innerHeight })
  const [isDragging, setIsDragging] = useState(false)
  const drag = useRef<{ sx: number; sy: number; cx: number; cy: number } | null>(null)
  const debounceTimer = useRef<ReturnType<typeof setTimeout> | null>(null)

  // keep canvas filling the window
  useEffect(() => {
    const onResize = () => setSize({ w: window.innerWidth, h: window.innerHeight })
    window.addEventListener("resize", onResize)
    return () => window.removeEventListener("resize", onResize)
  }, [])

  // fetch stars for the current camera position, with buffer zone
  const fetchStars = useCallback(async (cam: { x: number; y: number }) => {
    const hw = (size.w / 2 / ZOOM) * BUFFER
    const hh = (size.h / 2 / ZOOM) * BUFFER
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
      const stars = data.stars ?? []
      console.log(`Loaded ${stars.length} stars, ${stars.filter((s: Star) => s.connections?.length).length} with connections`)
      setStars(stars)
    } catch (err) {
      console.error("Failed to fetch stars:", err)
    }
  }, [size])

  // debounce the fetch so we don't spam the API while dragging
  useEffect(() => {
    if (debounceTimer.current) clearTimeout(debounceTimer.current)
    debounceTimer.current = setTimeout(() => fetchStars(camera), DEBOUNCE_MS)
    return () => { if (debounceTimer.current) clearTimeout(debounceTimer.current) }
  }, [camera, fetchStars])

  // draw whenever stars or camera changes
  useEffect(() => {
    const canvas = canvasRef.current
    const ctx = canvas?.getContext("2d")
    if (!canvas || !ctx) return

    ctx.clearRect(0, 0, canvas.width, canvas.height)

    // build a lookup so we can find the screen position of connected stars
    const starMap = new Map(stars.map(s => [s.id, s]))
    const drawnEdges = new Set<string>()

    // draw constellation lines first (behind stars)
    for (const star of stars) {
      for (const connId of (star.connections ?? []).filter(Boolean)) {
        const edgeKey = [star.id, connId].sort().join("|")
        if (drawnEdges.has(edgeKey)) continue
        const other = starMap.get(connId)
        if (!other) continue  // connected star is outside the loaded viewport
        drawnEdges.add(edgeKey)

        const sx1 = (star.x - camera.x) * ZOOM + canvas.width / 2
        const sy1 = (star.y - camera.y) * ZOOM + canvas.height / 2
        const sx2 = (other.x - camera.x) * ZOOM + canvas.width / 2
        const sy2 = (other.y - camera.y) * ZOOM + canvas.height / 2

        const strength = (star.intensity + other.intensity) / 2
        ctx.beginPath()
        ctx.moveTo(sx1, sy1)
        ctx.lineTo(sx2, sy2)
        ctx.strokeStyle = `rgba(160, 195, 255, ${strength * 0.6})`
        ctx.lineWidth = 1.2
        ctx.stroke()
      }
    }

    for (const star of stars) {
      // world → screen
      const sx = (star.x - camera.x) * ZOOM + canvas.width / 2
      const sy = (star.y - camera.y) * ZOOM + canvas.height / 2

      const r = Math.max(1.5, star.intensity * 3)
      const alpha = 0.4 + star.intensity * 0.6

      // soft glow halo
      const glow = ctx.createRadialGradient(sx, sy, 0, sx, sy, r * 5)
      glow.addColorStop(0, `rgba(180, 210, 255, ${alpha * 0.25})`)
      glow.addColorStop(1, "rgba(0, 0, 0, 0)")
      ctx.beginPath()
      ctx.arc(sx, sy, r * 5, 0, Math.PI * 2)
      ctx.fillStyle = glow
      ctx.fill()

      // star core
      ctx.beginPath()
      ctx.arc(sx, sy, r, 0, Math.PI * 2)
      ctx.fillStyle = `rgba(220, 235, 255, ${alpha})`
      ctx.fill()
    }
  }, [stars, camera, size])

  const onMouseDown = (e: React.MouseEvent) => {
    drag.current = { sx: e.clientX, sy: e.clientY, cx: camera.x, cy: camera.y }
    setIsDragging(true)
  }

  const onMouseMove = (e: React.MouseEvent) => {
    if (!drag.current) return
    setCamera({
      x: drag.current.cx - (e.clientX - drag.current.sx) / ZOOM,
      y: drag.current.cy - (e.clientY - drag.current.sy) / ZOOM,
    })
  }

  const onMouseUp = () => {
    drag.current = null
    setIsDragging(false)
  }

  return (
    <canvas
      ref={canvasRef}
      width={size.w}
      height={size.h}
      style={{ display: "block", cursor: isDragging ? "grabbing" : "grab" }}
      onMouseDown={onMouseDown}
      onMouseMove={onMouseMove}
      onMouseUp={onMouseUp}
      onMouseLeave={onMouseUp}
    />
  )
}
