import { useState, useEffect } from 'react'
import { getHex } from '../api.js'
import { hexToRows } from '../lib/format.js'
import HexGrid from './HexGrid.jsx'

const MONO = 'ui-monospace, "Cascadia Code", "Source Code Pro", Menlo, Consolas, monospace'

export default function HexViewer({ imageId, offset: initialOffset = 0, length = 256, headerLength = 0 }) {
  const [offset,   setOffset]   = useState(initialOffset)
  const [inputVal, setInputVal] = useState(String(initialOffset))
  const [rows,     setRows]     = useState([])
  const [loading,  setLoading]  = useState(false)
  const [error,    setError]    = useState(null)

  useEffect(() => {
    if (imageId == null) return
    let cancelled = false
    setLoading(true)
    setError(null)
    getHex(imageId, offset, length)
      .then(data => {
        if (cancelled) return
        setRows(hexToRows(data.hex, data.offset))
        setLoading(false)
      })
      .catch(err => {
        if (cancelled) return
        setError(err)
        setLoading(false)
      })
    return () => { cancelled = true }
  }, [imageId, offset, length])

  useEffect(() => {
    setOffset(initialOffset)
    setInputVal(String(initialOffset))
  }, [initialOffset])

  function goTo(n) {
    const clamped = Math.max(0, n)
    setOffset(clamped)
    setInputVal(String(clamped))
  }

  function handleOffsetSubmit(e) {
    e.preventDefault()
    const raw = inputVal.trim()
    const parsed = raw.startsWith('0x') || raw.startsWith('0X')
      ? parseInt(raw, 16) : parseInt(raw, 10)
    if (Number.isFinite(parsed)) goTo(parsed)
  }

  if (loading) return (
    <p style={{ fontSize: '13px', color: 'var(--color-muted)', margin: '8px 0' }}>Loading hex…</p>
  )
  if (error) return (
    <p style={{ fontSize: '13px', color: 'var(--color-corrupt)', margin: '8px 0' }}>
      Hex failed: {String(error.detail ?? error)} ({error.status ?? '—'})
    </p>
  )
  if (rows.length === 0) return (
    <p style={{ fontSize: '13px', color: 'var(--color-muted)', margin: '8px 0' }}>No hex data.</p>
  )

  return (
    <div style={{ overflowX: 'auto' }}>
      <form onSubmit={handleOffsetSubmit}
        style={{ display: 'flex', gap: '8px', alignItems: 'center', marginBottom: '8px', flexWrap: 'wrap' }}>
        <label style={{ fontSize: '12px', color: 'var(--color-muted)' }}>
          Offset
          <input type="text" value={inputVal} onChange={e => setInputVal(e.target.value)}
            style={{ fontFamily: MONO, fontSize: '13px', width: '120px', marginLeft: '6px' }}
            aria-label="Byte offset (decimal or 0x hex)" />
        </label>
        <button type="submit" className="btn-ghost" style={{ fontSize: '12px', padding: '2px 8px' }}>Go</button>
        <button type="button" className="btn-ghost" disabled={offset === 0}
          onClick={() => goTo(offset - length)}
          style={{ fontSize: '12px', padding: '2px 8px' }}>← Prev</button>
        <button type="button" className="btn-ghost"
          onClick={() => goTo(offset + length)}
          style={{ fontSize: '12px', padding: '2px 8px' }}>Next →</button>
      </form>

      <HexGrid rows={rows} pageOffset={offset} headerLength={headerLength} />
    </div>
  )
}
