import { useEffect, useRef, useState } from 'react'
import { getHex } from '../api.js'
import { formatBytes, formatOffset, hexToRows, parseOffset } from '../lib/format.js'
import HexGrid from './HexGrid.jsx'

const PAGE = 256

// Candidate-aware hex window. Stale responses are dropped via a sequence counter:
// only the reply whose number still matches the latest request is applied.
export default function HexViewer({ imageId, candidate = null, imageSize = null, offset: initialOffset = 0 }) {
  const seq = useRef(0)

  const base = candidate ? Math.max(0, Math.floor(candidate.start_offset / 16) * 16) : initialOffset
  const [prevBase, setPrevBase] = useState(base)
  const [offset, setOffset] = useState(base)
  const [input, setInput] = useState(String(base))
  const [invalid, setInvalid] = useState(null)
  const [state, setState] = useState({ key: null, rows: null, error: null })

  if (prevBase !== base) {
    setPrevBase(base)
    setOffset(base)
    setInput(String(base))
    setInvalid(null)
  }

  const requestKey = imageId == null ? null : `${imageId}:${offset}`
  const loading = requestKey !== null && state.key !== requestKey
  const rows = state.key === requestKey ? state.rows : null
  const error = state.key === requestKey ? state.error : null

  useEffect(() => {
    if (imageId == null) return
    const key = `${imageId}:${offset}`
    const mine = ++seq.current
    getHex(imageId, offset, PAGE)
      .then(data => {
        if (mine !== seq.current) return           // a newer request superseded this one
        try {
          setState({ key, rows: hexToRows(data.hex, data.offset), error: null })
        } catch {
          setState({ key, rows: null, error: { detail: 'invalid hex from server', status: null } })
        }
      })
      .catch(err => {
        if (mine !== seq.current) return
        setState({ key, rows: null, error: err })
      })
  }, [imageId, offset])

  const clampLo = 0
  const clampHi = imageSize != null ? Math.max(0, imageSize - PAGE) : null

  function goTo(n) {
    let next = Math.max(clampLo, n)
    if (clampHi != null) next = Math.min(next, clampHi)
    setOffset(next)
    setInput(String(next))
    setInvalid(null)
  }

  function handleSubmit(e) {
    e.preventDefault()
    const parsed = parseOffset(input)
    if (parsed === null) { setInvalid('Enter a decimal or 0x hex offset.'); return }
    goTo(parsed)
  }

  const lastByte = rows && rows.length
    ? rows[rows.length - 1].offset + rows[rows.length - 1].bytes.length - 1
    : null
  const hiStart = candidate ? candidate.start_offset : null
  const hiEnd = candidate ? candidate.start_offset + (candidate.header_length ?? 0) : null

  if (imageId == null) {
    return <p style={MUTED}>No image selected.</p>
  }
  if (loading) return <p style={MUTED}>Loading hex…</p>
  if (error) {
    return (
      <p style={{ ...MUTED, color: 'var(--color-corrupt)' }}>
        Hex failed: {String(error.detail ?? error)} ({error.status ?? '—'})
      </p>
    )
  }
  if (!rows) return <p style={MUTED}>No hex data.</p>

  const btn = { fontSize: '12px', padding: '2px 8px' }

  return (
    <div style={{ overflowX: 'auto' }}>
      <form onSubmit={handleSubmit} style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', alignItems: 'center', marginBottom: '8px' }}>
        <label style={{ fontSize: '12px', color: 'var(--color-muted)', display: 'flex', alignItems: 'center', gap: '6px' }}>
          offset
          <input
            type="text" value={input} aria-label="Byte offset (decimal or 0x hex)"
            className="mono" style={{ fontSize: '13px', width: '120px' }}
            onChange={e => setInput(e.target.value)}
          />
        </label>
        <button type="submit" className="btn-ghost" style={btn}>Go</button>
        <button type="button" className="btn-ghost" style={btn} disabled={offset === 0}
          onClick={() => goTo(offset - PAGE)}>Previous {PAGE}</button>
        <button type="button" className="btn-ghost" style={btn}
          disabled={clampHi != null && offset >= clampHi}
          onClick={() => goTo(offset + PAGE)}>Next {PAGE}</button>
        {candidate && (
          <>
            <button type="button" className="btn-ghost" style={btn}
              onClick={() => goTo(Math.floor(candidate.start_offset / 16) * 16)}>Go to start</button>
            <button type="button" className="btn-ghost" style={btn}
              onClick={() => goTo(Math.max(0, Math.floor((candidate.end_offset - PAGE) / 16) * 16))}>Go to end</button>
          </>
        )}
      </form>

      {invalid && (
        <p style={{ margin: '0 0 6px', fontSize: '12px', color: 'var(--color-corrupt)' }}>{invalid}</p>
      )}

      <p className="mono" style={{ margin: '0 0 8px', fontSize: '12px', color: 'var(--color-muted)' }}>
        bytes {formatOffset(offset)} to {formatOffset(lastByte ?? offset + PAGE - 1)}
        {imageSize != null ? ` of ${formatBytes(imageSize)}` : ''}
      </p>

      <HexGrid rows={rows} highlightStart={hiStart} highlightEnd={hiEnd} />
    </div>
  )
}

const MUTED = { margin: '8px 0', fontSize: '13px', color: 'var(--color-muted)' }
