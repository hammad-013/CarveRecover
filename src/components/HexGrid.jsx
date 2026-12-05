import { formatOffsetHex } from '../lib/format.js'

const MONO = 'ui-monospace, "Cascadia Code", "Source Code Pro", Menlo, Consolas, monospace'

function isHeader(rowOffset, colIndex, pageOffset, headerLength) {
  if (!headerLength) return false
  const abs = rowOffset + colIndex
  return abs >= pageOffset && abs < pageOffset + headerLength
}

function ByteCell({ value, highlight }) {
  if (!value) {
    return <span style={{ display: 'inline-block', width: '24px' }}>{' '}</span>
  }
  return (
    <span style={{
      display:         'inline-block',
      width:           '24px',
      textAlign:       'right',
      paddingRight:    '4px',
      backgroundColor: highlight
        ? 'color-mix(in srgb, var(--color-ink) 8%, transparent)'
        : 'transparent',
      borderRadius: '2px',
    }}>
      {value}
    </span>
  )
}

export default function HexGrid({ rows, pageOffset, headerLength }) {
  return (
    <table style={{ borderCollapse: 'collapse', fontFamily: MONO, fontSize: '13px', width: '100%' }}
      aria-label="Hex dump">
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
                <ByteCell key={i} value={b} highlight={isHeader(row.offset, i, pageOffset, headerLength)} />
              ))}
            </td>
            <td style={tdStyle}>
              {row.bytes.slice(8, 16).map((b, i) => (
                <ByteCell key={i+8} value={b} highlight={isHeader(row.offset, i+8, pageOffset, headerLength)} />
              ))}
            </td>
            <td style={{ ...tdStyle, color: 'var(--color-muted)', paddingLeft: '12px', whiteSpace: 'pre' }}>
              {row.ascii}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

const thStyle = {
  fontSize: '12px', color: 'var(--color-muted)', fontWeight: 400,
  textAlign: 'left', padding: '4px 0',
  borderBottom: '1px solid var(--color-line)', whiteSpace: 'nowrap',
}
const tdStyle = { padding: '1px 0', verticalAlign: 'top', whiteSpace: 'nowrap' }
