import { useState, useEffect } from 'react'
import { getHex } from '../api.js'
import { hexToRows, formatOffsetHex } from '../lib/format.js'

const MONO = 'ui-monospace, "Cascadia Code", "Source Code Pro", Menlo, Consolas, monospace'

export default function HexViewer({ imageId, offset: initialOffset = 0, length = 256, headerLength = 0 }) {
  const [offset, setOffset]       = useState(initialOffset)
  const [inputVal, setInputVal]   = useState(String(initialOffset))
  const [rows, setRows]           = useState([])
  const [loading, setLoading]     = useState(false)
  const [error, setError]         = useState(null)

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

  function goTo(newOffset) {
    const clamped = Math.max(0, newOffset)
    setOffset(clamped)
    setInputVal(String(clamped))
  }

  function handleOffsetSubmit(e) {
    e.preventDefault()
    const raw = inputVal.trim()
    const parsed = raw.startsWith('0x') || raw.startsWith('0X')
      ? parseInt(raw, 16)
      : parseInt(raw, 10)
    if (!Number.isFinite(parsed)) return
    goTo(parsed)
  }

  if (loading) {
    return <p style={{ fontSize: '13px', color: 'var(--color-muted)', margin: '8px 0' }}>Loading hex…</p>
  }
  if (error) {
    return (
      <p style={{ fontSize: '13px', color: 'var(--color-corrupt)', margin: '8px 0' }}>
        Hex failed: {String(error.detail ?? error)} ({error.status ?? '—'})
      </p>
    )
  }

  return (
    <div style={{ overflowX: 'auto' }}>
      <form
        onSubmit={handleOffsetSubmit}
        style={{ display: 'flex', gap: '8px', alignItems: 'center', marginBottom: '8px', flexWrap: 'wrap' }}
      >
        <label style={{ fontSize: '12px', color: 'var(--color-muted)' }}>
          Offset
          <input
            type="text"
            value={inputVal}
            onChange={e => setInputVal(e.target.value)}
            style={{
              fontFamily: MONO,
              fontSize: '13px',
              width: '120px',
              marginLeft: '6px',
            }}
            aria-label="Byte offset (decimal or 0x hex)"
          />
        </label>
        <button type="submit" className="btn-ghost" style={{ fontSize: '12px', padding: '2px 8px' }}>Go</button>
        <button
          type="button"
          className="btn-ghost"
          disabled={offset === 0}
          onClick={() => goTo(offset - length)}
          style={{ fontSize: '12px', padding: '2px 8px' }}
        >
          ← Prev
        </button>
        <button
          type="button"
          className="btn-ghost"
          onClick={() => goTo(offset + length)}
          style={{ fontSize: '12px', padding: '2px 8px' }}
        >
          Next →
        </button>
      </form>

      <table
        style={{
          borderCollapse: 'collapse',
          fontFamily: MONO,
          fontSize: '13px',
          width: '100%',
        }}
        aria-label="Hex dump"
      >
        <thead>
          <tr>
            <th style={thStyle}>Offset</th>
            <th style={{ ...thStyle, letterSpacing: '0.05em' }}>00 01 02 03 04 05 06 07</th>
            <th style={{ ...thStyle, letterSpacing: '0.05em' }}>08 09 0A 0B 0C 0D 0E 0F</th>
            <th style={thStyle}>ASCII</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(row => (
            <tr key={row.offset}>
              <td style={{ ...tdStyle, color: 'var(--color-muted)', paddingRight: '16px', whiteSpace: 'nowrap' }}>
                {formatOffsetHex(row.offset)}
              </td>

              <td style={tdStyle}>
                {row.bytes.slice(0, 8).map((b, i) => (
                  <ByteCell
                    key={i}
                    value={b}
                    highlight={isHeader(row.offset, i, offset, headerLength)}
                  />
                ))}
              </td>

              <td style={tdStyle}>
                {row.bytes.slice(8, 16).map((b, i) => (
                  <ByteCell
                    key={i + 8}
                    value={b}
                    highlight={isHeader(row.offset, i + 8, offset, headerLength)}
                  />
                ))}
              </td>

              <td style={{ ...tdStyle, color: 'var(--color-muted)', paddingLeft: '12px', whiteSpace: 'pre' }}>
                {row.ascii}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function isHeader(rowOffset, colIndex, pageOffset, headerLength) {
  if (!headerLength) return false
  const absoluteByteIndex = rowOffset + colIndex
  return absoluteByteIndex >= pageOffset && absoluteByteIndex < pageOffset + headerLength
}

function ByteCell({ value, highlight }) {
  if (!value) {
    return <span style={{ display: 'inline-block', width: '24px' }}> </span>
  }
  return (
    <span
      style={{
        display:         'inline-block',
        width:           '24px',
        textAlign:       'right',
        paddingRight:    '4px',
        backgroundColor: highlight ? 'rgba(26,26,26,0.08)' : 'transparent',
        borderRadius:    '2px',
      }}
    >
      {value}
    </span>
  )
}

const thStyle = {
  fontSize:    '12px',
  color:       'var(--color-muted)',
  fontWeight:  400,
  textAlign:   'left',
  padding:     '4px 0',
  borderBottom: '1px solid var(--color-line)',
  whiteSpace:  'nowrap',
}

const tdStyle = {
  padding:    '1px 0',
  verticalAlign: 'top',
  whiteSpace: 'nowrap',
}
