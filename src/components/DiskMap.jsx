import { useEffect, useMemo, useRef, useState } from 'react'
import { formatBytes, formatOffset } from '../lib/format.js'
import { bucketCandidates } from '../lib/visual.js'
import StatusLabel from './StatusLabel.jsx'

const STATUS_COLOR = {
  valid:        'var(--color-valid)',
  corrupt:      'var(--color-corrupt)',
  truncated:    'var(--color-truncated)',
  size_guessed: 'var(--color-size-guessed)',
  rejected:     'var(--color-rejected)',
}
const BAR = 32
const STATUS_ORDER = ['valid', 'corrupt', 'truncated', 'size_guessed', 'rejected']
const EMPTY = []

// Binary search: last bucket whose px <= x.
function bucketAt(buckets, px) {
  let lo = 0
  let hi = buckets.length - 1
  let found = -1
  while (lo <= hi) {
    const mid = (lo + hi) >> 1
    if (buckets[mid].px <= px) { found = mid; lo = mid + 1 } else { hi = mid - 1 }
  }
  if (found === -1) return -1
  const b = buckets[found]
  return px <= b.px + b.width ? found : -1
}

export default function DiskMap({
  candidates, imageSize, selectedId, onSelect,
  bytesScanned, showRejected = false, onToggleRejected, rejectedTotal,
}) {
  const wrapRef = useRef(null)
  const barRef = useRef(null)
  const [width, setWidth] = useState(0)

  useEffect(() => {
    const el = wrapRef.current
    if (!el || typeof ResizeObserver === 'undefined') return
    const ro = new ResizeObserver(entries => {
      setWidth(Math.round(entries[0].contentRect.width))
    })
    ro.observe(el)
    return () => ro.disconnect()
  }, [])

  const list = candidates ?? EMPTY
  const visible = useMemo(
    () => (showRejected ? list : list.filter(c => c.status !== 'rejected')),
    [list, showRejected],
  )
  const byId = useMemo(() => {
    const m = new Map()
    for (const c of list) m.set(c.id, c)
    return m
  }, [list])
  const buckets = useMemo(
    () => bucketCandidates(visible, imageSize, width || 1),
    [visible, imageSize, width],
  )

  const [tip, setTip] = useState(null) // {text: [lines], x}

  const scanning = bytesScanned != null && imageSize > 0 && bytesScanned < imageSize
  const scanPct = scanning ? Math.min(100, (bytesScanned / imageSize) * 100) : 0

  const counts = useMemo(() => {
    const c = { valid: 0, corrupt: 0, truncated: 0, size_guessed: 0, rejected: 0 }
    for (const cand of list) if (c[cand.status] !== undefined) c[cand.status] += 1
    return c
  }, [list])

  function bucketTooltip(idx) {
    const b = buckets[idx]
    if (!b) return null
    if (b.count === 1) {
      const cand = byId.get(b.ids[0])
      if (!cand) return null
      return [
        cand.file_type,
        formatOffset(cand.start_offset),
        formatBytes(cand.size_bytes),
        cand.status.replace('_', ' '),
      ]
    }
    return [
      `${b.count} candidates merged`,
      `${formatOffset(b.firstStart)} to ${formatOffset(b.endOffset)}`,
      `worst status: ${b.worstStatus.replace('_', ' ')}`,
    ]
  }

  function pointerBucket(e) {
    const rect = barRef.current.getBoundingClientRect()
    const px = Math.floor(e.clientX - rect.left)
    const idx = bucketAt(buckets, px)
    return { idx, px }
  }

  function handleMove(e) {
    const { idx, px } = pointerBucket(e)
    if (idx === -1) { setTip(null); return }
    const lines = bucketTooltip(idx)
    setTip(lines ? { lines, x: Math.max(0, Math.min(px + 12, width - 190)) } : null)
  }

  function handleClick(e) {
    const { idx } = pointerBucket(e)
    if (idx === -1) return
    const ids = buckets[idx].ids
    const pos = selectedId != null ? ids.indexOf(selectedId) : -1
    onSelect(ids[(pos + 1) % ids.length])
  }

  function handleKey(e) {
    const ordered = visible.slice().sort((a, b) => a.start_offset - b.start_offset)
    if (ordered.length === 0) return
    const pos = ordered.findIndex(c => c.id === selectedId)
    let target = -1
    if (e.key === 'Home') target = 0
    else if (e.key === 'End') target = ordered.length - 1
    else if (e.key === 'ArrowRight') target = pos === -1 ? 0 : Math.min(pos + 1, ordered.length - 1)
    else if (e.key === 'ArrowLeft') target = pos === -1 ? 0 : Math.max(pos - 1, 0)
    else return
    e.preventDefault()
    onSelect(ordered[target].id)
  }

  const selected = selectedId != null ? byId.get(selectedId) : null

  return (
    <div ref={wrapRef} style={{ width: '100%' }}>
      <div
        tabIndex={0}
        role="group"
        aria-label={`Disk map, ${list.length} candidates`}
        onKeyDown={handleKey}
        style={{ outline: 'none' }}
      >
        <div
          ref={barRef}
          onClick={handleClick}
          onPointerMove={handleMove}
          onPointerLeave={() => setTip(null)}
          style={{
            position: 'relative', width: '100%', height: `${BAR}px`,
            border: '1px solid var(--color-line)', background: 'var(--color-surface)',
            overflow: 'hidden', borderRadius: '2px', cursor: 'pointer',
          }}
        >
          {scanning && (
            <>
              <div style={{
                position: 'absolute', left: 0, top: 0, bottom: 0,
                width: `${scanPct}%`, background: 'var(--color-hover)',
              }} />
              <div style={{
                position: 'absolute', top: 0, bottom: 0,
                left: `${scanPct}%`, width: '1px', background: 'var(--color-ink)',
              }} />
              <div className="mono" style={{
                position: 'absolute', top: '2px', right: '4px', fontSize: '12px',
                color: 'var(--color-muted)', background: 'var(--color-surface)',
                padding: '0 3px',
              }}>
                scanning {Math.round(scanPct)}%
              </div>
            </>
          )}

          {buckets.map((b, i) => {
            const isSel = selectedId != null && b.ids.includes(selectedId)
            return (
              <div key={i} aria-hidden="true" style={{
                position: 'absolute', top: '1px', bottom: '1px',
                left: `${b.px}px`, width: `${b.width}px`,
                background: STATUS_COLOR[b.worstStatus] ?? 'var(--color-muted)',
                outline: isSel ? '2px solid var(--color-ink)' : 'none',
                outlineOffset: isSel ? '-2px' : 0,
                zIndex: isSel ? 2 : 1,
              }} />
            )
          })}

          {tip && (
            <div style={{
              position: 'absolute', top: '2px', left: `${tip.x}px`, zIndex: 10,
              background: 'var(--color-surface)', border: '1px solid var(--color-line)',
              borderRadius: '2px', padding: '4px 8px', pointerEvents: 'none',
              fontSize: '12px', color: 'var(--color-ink)', whiteSpace: 'nowrap',
            }}>
              {tip.lines.map((line, j) => <div key={j} className={j === 1 ? 'mono' : undefined}>{line}</div>)}
            </div>
          )}
        </div>

        <div style={{ position: 'relative', height: '18px', marginTop: '2px' }}>
          {[0, 0.25, 0.5, 0.75, 1].map(t => (
            <span key={t} className="mono" style={{
              position: 'absolute', left: `${t * 100}%`,
              transform: t === 1 ? 'translateX(-100%)' : t === 0 ? 'none' : 'translateX(-50%)',
              fontSize: '12px', color: 'var(--color-muted)', whiteSpace: 'nowrap',
            }}>
              {formatBytes(Math.round(t * (imageSize || 0)))}
            </span>
          ))}
        </div>

        <div style={{ display: 'flex', gap: '16px', flexWrap: 'wrap', alignItems: 'center', marginTop: '6px' }}>
          {STATUS_ORDER.map(s => (
            <span key={s} style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', fontSize: '12px' }}>
              <StatusLabel status={s} /> <span style={{ color: 'var(--color-muted)' }}>{counts[s]}</span>
              {s === 'rejected' && onToggleRejected && (
                <button type="button" className="btn-plain" onClick={onToggleRejected}>
                  {showRejected ? 'Hide rejected' : 'Show rejected'}
                </button>
              )}
              {s === 'rejected' && rejectedTotal != null && rejectedTotal > counts.rejected && (
                <span className="mono" style={{ color: 'var(--color-muted)' }}>
                  rejected: showing {counts.rejected.toLocaleString()} of {rejectedTotal.toLocaleString()}
                </span>
              )}
            </span>
          ))}
        </div>

        <div aria-live="polite" style={{ position: 'absolute', width: '1px', height: '1px', overflow: 'hidden', clip: 'rect(0 0 0 0)' }}>
          {selected
            ? `Selected candidate ${selected.id}, ${selected.file_type} at ${formatOffset(selected.start_offset)}, ${selected.status}`
            : ''}
        </div>
      </div>
    </div>
  )
}
