import { useEffect, useRef, useState } from 'react'
import { formatOffset } from '../lib/format.js'
import { entropyToGray, summarizeEntropy } from '../lib/visual.js'

const HEIGHT = 12
const EMPTY = []

export default function EntropyStrip({ values, blockSize, imageSize }) {
  const wrapRef = useRef(null)
  const canvasRef = useRef(null)
  const [width, setWidth] = useState(0)
  const [hover, setHover] = useState(null) // {text, x}

  const list = values ?? EMPTY
  const block = blockSize || (imageSize && list.length ? Math.ceil(imageSize / list.length) : 0)

  useEffect(() => {
    const el = wrapRef.current
    if (!el || typeof ResizeObserver === 'undefined') return
    const ro = new ResizeObserver(entries => {
      setWidth(Math.round(entries[0].contentRect.width))
    })
    ro.observe(el)
    return () => ro.disconnect()
  }, [])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas || width === 0 || list.length === 0) return
    const dpr = window.devicePixelRatio || 1
    canvas.width = Math.round(width * dpr)
    canvas.height = HEIGHT * dpr
    canvas.style.width = `${width}px`
    canvas.style.height = `${HEIGHT}px`
    const ctx = canvas.getContext('2d')
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)

    for (let x = 0; x < width; x++) {
      // Map this pixel column to the slice of entropy values it represents,
      // then average them so more values than pixels still covers everything.
      const from = Math.floor((x / width) * list.length)
      const to = Math.max(from + 1, Math.floor(((x + 1) / width) * list.length))
      let sum = 0
      let n = 0
      for (let i = from; i < to && i < list.length; i++) { sum += list[i]; n += 1 }
      const gray = entropyToGray(n ? sum / n : 0)
      ctx.fillStyle = `rgb(${gray},${gray},${gray})`
      ctx.fillRect(x, 0, 1, HEIGHT)
    }
  }, [width, list])

  if (list.length === 0) {
    return (
      <div ref={wrapRef} style={{ width: '100%' }}>
        <p style={{ margin: 0, fontSize: '13px', color: 'var(--color-muted)' }}>No entropy data</p>
      </div>
    )
  }

  function handleMove(e) {
    const rect = e.currentTarget.getBoundingClientRect()
    const x = e.clientX - rect.left
    const idx = Math.min(list.length - 1, Math.floor((x / rect.width) * list.length))
    const start = idx * block
    const end = start + block
    setHover({
      text: `${formatOffset(start)} to ${formatOffset(end)} — entropy ${list[idx].toFixed(2)}`,
      x: Math.max(0, Math.min(x + 10, rect.width - 240)),
    })
  }

  const summary = summarizeEntropy(list)
  const aria = `Entropy per block. ${summary.highPct}% of blocks look compressed or random, ${summary.nearEmptyPct}% are nearly empty.`

  return (
    <div ref={wrapRef} style={{ width: '100%', position: 'relative' }}>
      <div
        role="img"
        aria-label={aria}
        onMouseMove={handleMove}
        onMouseLeave={() => setHover(null)}
        style={{ width: '100%', height: `${HEIGHT}px`, display: 'block' }}
      >
        <canvas ref={canvasRef} />
      </div>

      {hover && (
        <div className="mono" style={{
          position: 'absolute', top: '-22px', left: `${hover.x}px`,
          background: 'var(--color-surface)', border: '1px solid var(--color-line)',
          borderRadius: '2px', padding: '2px 6px', pointerEvents: 'none',
          fontSize: '12px', color: 'var(--color-ink)', whiteSpace: 'nowrap', zIndex: 5,
        }}>
          {hover.text}
        </div>
      )}

      <p style={{ margin: '4px 0 0', fontSize: '12px', color: 'var(--color-muted)' }}>
        Entropy per block, 0 to 8 bits per byte. A hint only, not proof of file type.
      </p>
      <p style={{ margin: '2px 0 0', fontSize: '12px', color: 'var(--color-muted)' }}>
        {summary.highPct}% of blocks look compressed or random, {summary.nearEmptyPct}% are nearly empty.
      </p>
    </div>
  )
}
