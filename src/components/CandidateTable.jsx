import { useState } from 'react'
import StatusLabel from './StatusLabel.jsx'
import HashText    from './HashText.jsx'
import { formatBytes, formatOffset, formatOffsetHex } from '../lib/format.js'
import { buildDownloadUrl } from '../api.js'

const FILTERS = ['all', 'valid', 'corrupt', 'truncated', 'size_guessed', 'rejected']

function filterLabel(f) {
  if (f === 'all')          return 'All'
  if (f === 'size_guessed') return 'Size guessed'
  return f.charAt(0).toUpperCase() + f.slice(1)
}

export default function CandidateTable({ candidates, selectedId, onSelect, recoveredMap, onRecover }) {
  const [filter, setFilter]         = useState('all')
  const [sortKey, setSortKey]       = useState('start_offset')
  const [sortAsc, setSortAsc]       = useState(true)
  const [recovering, setRecovering] = useState(false)

  if (!candidates || candidates.length === 0) {
    return <p style={{ fontSize: '13px', color: 'var(--color-muted)' }}>No candidates found.</p>
  }

  const filtered = filter === 'all' ? candidates : candidates.filter(c => c.status === filter)

  const sorted = [...filtered].sort((a, b) => {
    const av = sortKey === 'size_bytes' ? a.size_bytes : a.start_offset
    const bv = sortKey === 'size_bytes' ? b.size_bytes : b.start_offset
    return sortAsc ? av - bv : bv - av
  })

  function toggleSort(key) {
    if (sortKey === key) setSortAsc(a => !a)
    else { setSortKey(key); setSortAsc(true) }
  }

  async function handleRecoverAllValid() {
    setRecovering(true)
    const valid = candidates.filter(c => c.status === 'valid' && !recoveredMap.has(c.id))
    for (const c of valid) {
      await onRecover(c.id)
    }
    setRecovering(false)
  }

  function indicator(key) {
    if (sortKey !== key) return null
    return <span style={{ marginLeft: '4px' }}>{sortAsc ? '↑' : '↓'}</span>
  }

  const sortableHeader = (key, label) => (
    <th
      className="col-header"
      onClick={() => toggleSort(key)}
      style={{ cursor: 'pointer', userSelect: 'none', padding: '6px 10px', borderBottom: '1px solid var(--color-line)', textAlign: 'left', whiteSpace: 'nowrap' }}
    >
      {label}{indicator(key)}
    </th>
  )

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '10px', flexWrap: 'wrap', gap: '8px' }}>
        <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
          {FILTERS.map(f => (
            <button
              key={f}
              type="button"
              onClick={() => setFilter(f)}
              style={{
                fontSize:       '13px',
                padding:        '2px 8px',
                background:     'transparent',
                border:         'none',
                cursor:         'pointer',
                color:          filter === f ? 'var(--color-ink)' : 'var(--color-muted)',
                textDecoration: filter === f ? 'underline' : 'none',
                textUnderlineOffset: '3px',
                borderRadius:   '2px',
              }}
            >
              {filterLabel(f)}
            </button>
          ))}
        </div>

        <button
          type="button"
          className="btn-ghost"
          onClick={handleRecoverAllValid}
          disabled={recovering}
          style={{ fontSize: '12px' }}
        >
          {recovering ? 'Recovering…' : 'Recover all valid'}
        </button>
      </div>

      {sorted.length === 0 ? (
        <p style={{ fontSize: '13px', color: 'var(--color-muted)' }}>No candidates match this filter.</p>
      ) : (
        <div style={{ overflowX: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th className="col-header" style={thStyle}>#</th>
                <th className="col-header" style={thStyle}>Type</th>
                {sortableHeader('start_offset', 'Start offset')}
                {sortableHeader('size_bytes',   'Size')}
                <th className="col-header" style={thStyle}>Status</th>
                <th className="col-header" style={{ ...thStyle, minWidth: '160px' }}>Note</th>
                <th className="col-header" style={thStyle}>SHA-256</th>
                <th className="col-header" style={thStyle}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {sorted.map((c, idx) => {
                const recovered  = recoveredMap.get(c.id)
                const isSelected = c.id === selectedId

                return (
                  <tr
                    key={c.id}
                    className={isSelected ? 'selected' : ''}
                    onClick={() => onSelect(c.id)}
                    style={{ cursor: 'pointer' }}
                  >
                    <td style={{ color: 'var(--color-muted)', fontSize: '12px' }}>{idx + 1}</td>
                    <td style={{ fontFamily: 'ui-monospace, monospace', fontSize: '13px' }}>{c.file_type}</td>
                    <td
                      style={{ fontFamily: 'ui-monospace, monospace', fontSize: '13px', whiteSpace: 'nowrap' }}
                      title={String(c.start_offset)}
                    >
                      {formatOffsetHex(c.start_offset)}
                    </td>
                    <td style={{ whiteSpace: 'nowrap' }}>{formatBytes(c.size_bytes)}</td>
                    <td><StatusLabel status={c.status} /></td>
                    <td style={{ fontSize: '12px', color: 'var(--color-muted)', maxWidth: '240px', whiteSpace: 'normal', lineHeight: 1.4 }}>
                      {c.note || '—'}
                    </td>
                    <td>
                      <HashText hash={recovered?.sha256 ?? null} />
                    </td>
                    <td>
                      <ActionCell
                        candidate={c}
                        recovered={recovered}
                        onViewHex={() => onSelect(c.id)}
                        onRecover={() => onRecover(c.id)}
                      />
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

function ActionCell({ candidate, recovered, onViewHex, onRecover }) {
  return (
    <div style={{ display: 'flex', gap: '6px', alignItems: 'center', flexWrap: 'nowrap' }}>
      <button
        type="button"
        className="btn-ghost"
        onClick={e => { e.stopPropagation(); onViewHex() }}
        style={{ fontSize: '12px', padding: '2px 6px' }}
      >
        View hex
      </button>

      <button
        type="button"
        className="btn-ghost"
        disabled={!!recovered}
        onClick={e => { e.stopPropagation(); onRecover() }}
        style={{ fontSize: '12px', padding: '2px 6px' }}
      >
        Recover
      </button>

      {recovered ? (
        <a
          href={buildDownloadUrl(recovered.recovered_id)}
          download
          onClick={e => e.stopPropagation()}
          style={{
            fontSize:   '12px',
            padding:    '2px 6px',
            color:      'var(--color-ink)',
            border:     '1px solid var(--color-line)',
            borderRadius: '3px',
            textDecoration: 'none',
            whiteSpace: 'nowrap',
          }}
        >
          Download
        </a>
      ) : (
        <span style={{ fontSize: '12px', color: 'var(--color-line)', padding: '2px 6px' }}>
          Download
        </span>
      )}
    </div>
  )
}

const thStyle = {
  padding:     '6px 10px',
  borderBottom: '1px solid var(--color-line)',
  textAlign:   'left',
  whiteSpace:  'nowrap',
}
