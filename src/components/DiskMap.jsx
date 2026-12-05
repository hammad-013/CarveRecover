import { useState } from 'react'
import { formatBytes, formatOffsetHex } from '../lib/format.js'

const STATUS_COLOR = {
  valid:        'var(--color-valid)',
  corrupt:      'var(--color-corrupt)',
  truncated:    'var(--color-truncated)',
  size_guessed: 'var(--color-size-guessed)',
  rejected:     'var(--color-rejected)',
}

const BAR_HEIGHT = 32   // px
const MIN_WIDTH  = 2    // px

export default function DiskMap({ candidates, imageSize, selectedId, onSelect }) {
  const [hoverId, setHoverId] = useState(null)

  if (!candidates || candidates.length === 0) {
    return <p style={{ fontSize: '13px', color: 'var(--color-muted)' }}>No candidates to plot.</p>
  }

  const ticks = [0, 0.25, 0.5, 0.75, 1]

  return (
    <div>
      <div style={{
        position:   'relative',
        width:      '100%',
        height:     `${BAR_HEIGHT}px`,
        border:     '1px solid var(--color-line)',
        background: 'var(--color-surface)',
        overflow:   'hidden',
        borderRadius: '2px',
      }}>
        {candidates.map(c => {
          const leftPct  = (c.start_offset / imageSize) * 100
          const widthPct = (c.size_bytes   / imageSize) * 100
          const widthStyle = `max(${widthPct}%, ${MIN_WIDTH}px)`

          const isSelected = c.id === selectedId
          const isHovered  = c.id === hoverId
          const color      = STATUS_COLOR[c.status] ?? 'var(--color-muted)'

          return (
            <div
              key={c.id}
              role="button"
              tabIndex={0}
              aria-label={`${c.file_type} at ${formatOffsetHex(c.start_offset)}, ${formatBytes(c.size_bytes)}, ${c.status}`}
              onMouseEnter={() => setHoverId(c.id)}
              onMouseLeave={() => setHoverId(null)}
              onClick={() => onSelect(c.id)}
              onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') onSelect(c.id) }}
              style={{
                position:        'absolute',
                top:             '1px',
                bottom:          '1px',
                left:            `${leftPct}%`,
                width:           widthStyle,
                backgroundColor: color,
                cursor:          'pointer',
                outline:         isSelected ? '2px solid var(--color-ink)' : 'none',
                outlineOffset:   '1px',
                opacity:         isHovered && !isSelected ? 0.85 : 1,
                zIndex:          isSelected ? 2 : 1,
              }}
            >
              {isHovered && (
                <div style={{
                  position:   'absolute',
                  top:        `${BAR_HEIGHT + 4}px`,
                  left:       0,
                  zIndex:     10,
                  background: 'var(--color-surface)',
                  border:     '1px solid var(--color-line)',
                  borderRadius: '2px',
                  padding:    '6px 8px',
                  whiteSpace: 'nowrap',
                  fontSize:   '12px',
                  color:      'var(--color-ink)',
                  pointerEvents: 'none', 
                }}>
                  <div style={{ fontWeight: 600 }}>{c.file_type}</div>
                  <div style={{ fontFamily: 'ui-monospace, monospace' }}>{formatOffsetHex(c.start_offset)}</div>
                  <div>{formatBytes(c.size_bytes)}</div>
                  <div>{c.status.replace('_', ' ')}</div>
                </div>
              )}
            </div>
          )
        })}
      </div>

      <div style={{ position: 'relative', height: '20px', marginTop: '2px' }}>
        {ticks.map(t => (
          <span
            key={t}
            style={{
              position:   'absolute',
              left:       `${t * 100}%`,
              transform:  t === 1 ? 'translateX(-100%)' : t === 0 ? 'none' : 'translateX(-50%)',
              fontSize:   '12px',
              fontFamily: 'ui-monospace, "Cascadia Code", monospace',
              color:      'var(--color-muted)',
              whiteSpace: 'nowrap',
            }}
          >
            {formatBytes(Math.round(t * imageSize))}
          </span>
        ))}
      </div>
    </div>
  )
}
