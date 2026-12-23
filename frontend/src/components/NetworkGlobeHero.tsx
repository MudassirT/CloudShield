import { useEffect, useRef, useState } from 'react'
import { Pause, Play } from 'lucide-react'

/**
 * Lightweight 3D-projected cloud-network globe on Canvas 2D.
 * - Explains multi-tenant cloud nodes protected by a two-tier shield ring.
 * - Respects prefers-reduced-motion and pauses cleanly.
 * - Lower node count on narrow screens / low-memory devices for smooth 60 fps.
 */
export function NetworkGlobeHero() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const [paused, setPaused] = useState(false)

  useEffect(() => {
    const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    const lowPower =
      window.innerWidth < 640 ||
      ((navigator as Navigator & { deviceMemory?: number }).deviceMemory ?? 8) <= 4
    const nodeCount = lowPower ? 18 : 34
    const radius = 92

    // Deterministic Fibonacci sphere points (no Math.random())
    const nodes = Array.from({ length: nodeCount }, (_, i) => {
      const phi = Math.acos(1 - (2 * (i + 0.5)) / nodeCount)
      const theta = Math.PI * (1 + Math.sqrt(5)) * i
      return {
        x: Math.sin(phi) * Math.cos(theta),
        y: Math.cos(phi),
        z: Math.sin(phi) * Math.sin(theta),
        tone: i % 9 === 0 ? '#f87171' : i % 5 === 0 ? '#fbbf24' : '#22d3ee',
      }
    })

    let angle = 0.4
    let rafId = 0

    const draw = () => {
      const w = canvas.width
      const h = canvas.height
      const cx = w / 2
      const cy = h / 2
      ctx.clearRect(0, 0, w, h)

      // Outer shield ring
      ctx.beginPath()
      ctx.arc(cx, cy, radius + 16, 0, Math.PI * 2)
      ctx.strokeStyle = 'rgba(34, 211, 238, 0.25)'
      ctx.lineWidth = 1.5
      ctx.setLineDash([6, 6])
      ctx.stroke()
      ctx.setLineDash([])

      // Core glow
      const grad = ctx.createRadialGradient(cx, cy, 8, cx, cy, radius + 10)
      grad.addColorStop(0, 'rgba(34, 211, 238, 0.14)')
      grad.addColorStop(1, 'rgba(4, 8, 18, 0)')
      ctx.fillStyle = grad
      ctx.beginPath()
      ctx.arc(cx, cy, radius + 10, 0, Math.PI * 2)
      ctx.fill()

      const cosA = Math.cos(angle)
      const sinA = Math.sin(angle)
      const projected = nodes.map((n) => {
        const rx = n.x * cosA - n.z * sinA
        const rz = n.x * sinA + n.z * cosA
        const scale = 2.4 / (3.2 - rz)
        return {
          px: cx + rx * radius * scale,
          py: cy + n.y * radius * scale,
          z: rz,
          tone: n.tone,
        }
      })

      // Subtle connecting lines between nearby front nodes
      ctx.lineWidth = 0.8
      for (let i = 0; i < projected.length; i++) {
        const a = projected[i]
        if (a.z < -0.2) continue
        for (let j = i + 1; j < projected.length; j++) {
          const b = projected[j]
          if (b.z < -0.2) continue
          const dx = a.px - b.px
          const dy = a.py - b.py
          if (dx * dx + dy * dy < 48 * 48) {
            ctx.strokeStyle = 'rgba(56, 189, 248, 0.18)'
            ctx.beginPath()
            ctx.moveTo(a.px, a.py)
            ctx.lineTo(b.px, b.py)
            ctx.stroke()
          }
        }
      }

      // Draw nodes
      projected
        .sort((a, b) => a.z - b.z)
        .forEach((p) => {
          const alpha = 0.3 + (p.z + 1) * 0.35
          const size = 2.2 + (p.z + 1) * 1.4
          ctx.beginPath()
          ctx.arc(p.px, p.py, size, 0, Math.PI * 2)
          ctx.fillStyle = p.tone
          ctx.globalAlpha = Math.min(1, Math.max(0.2, alpha))
          ctx.fill()
        })
      ctx.globalAlpha = 1

      if (!paused && !prefersReduced) {
        angle += 0.006
        rafId = requestAnimationFrame(draw)
      }
    }

    draw()
    return () => cancelAnimationFrame(rafId)
  }, [paused])

  return (
    <div className="relative flex flex-col items-center justify-center">
      <canvas
        ref={canvasRef}
        width={260}
        height={240}
        className="w-[240px] h-[220px] md:w-[260px] md:h-[240px]"
        aria-label="Conceptual rotating cloud network protected by CloudShield ring"
      />
      <div className="flex items-center gap-3 text-[11px] text-slate-400">
        <span className="inline-flex items-center gap-1">
          <span className="h-2 w-2 rounded-full bg-cyan-400" /> Safe
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="h-2 w-2 rounded-full bg-amber-400" /> Suspicious
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="h-2 w-2 rounded-full bg-red-400" /> Attack
        </span>
        <button
          onClick={() => setPaused((p) => !p)}
          className="inline-flex items-center gap-1 rounded border border-slate-700 bg-navy-900 px-2 py-0.5 text-slate-200 hover:border-cyan-400/50"
          aria-label={paused ? 'Resume globe rotation' : 'Pause globe rotation'}
        >
          {paused ? <Play className="h-3 w-3" /> : <Pause className="h-3 w-3" />}
          <span>{paused ? 'Play' : 'Pause'}</span>
        </button>
      </div>
    </div>
  )
}
