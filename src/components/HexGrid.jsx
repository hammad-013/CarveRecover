import { formatOffset } from '../lib/format.js'

// Highlighted bytes get the hover tint plus a 1px ink underline so the header
// range is visible in both the hex and the ASCII columns.
function cellStyle(highlight) {
  return {
    display: 'inline-block',
    width: '22px',
    textAlign: 'right',
    backgroundColor: highlight
      ? 'color-mix(in srgb, var(--color-ink) 8%, transparent)'
      : 'transparent',
    borderBottom: highlight ? '1px solid var(--color-ink)' : '1px solid transparent',
  }
}

const asciiStyle = highlight => ({
  display: 'inline-block',
  width: '8px',
  backgroundColor: highlight
    ? 'color-mix(in srgb, var(--color-ink) 8%, transparent)'
    : 'transparent',
  borderBottom: highlight ? '1px solid var(--color-ink)' : '1px solid transparent',
})

const HEX2 = n => n.toString(16).padStart(2, '0')

export default function HexGrid({ rows, highlightStart, highlightEnd }) {
  const hi = (abs) => highlightStart != null && highlightEnd != null
    && abs >= highlightStart && abs < highlightEnd

  return (
    <table className="mono" style={{ borderCollapse: 'collapse', width: '100%' }} aria-label="Hex dump">
      <thead>
        <tr>
          <th style={TH}>offset</th>
          <th style={TH}>00 01 02 03 04 05 06 07</th>
          <th style={TH}>08 09 0a 0b 0c 0d 0e 0f</th>
          <th style={TH}>ascii</th>
        </tr>
      </thead>
      <tbody>
        {rows.map(row => (
          <tr key={row.offset} style={{ height: '20px' }}>
            <td style={{ ...TD, color: 'var(--color-muted)', paddingRight: '16px' }}>
              {formatOffset(row.offset)}
            </td>
            <td style={TD}>
              {row.bytes.slice(0, 8).map((b, i) => (
                <span key={i} style={cellStyle(hi(row.offset + i))}>{HEX2(b)}</span>
              ))}
            </td>
            <td style={TD}>
              {row.bytes.slice(8, 16).map((b, i) => (
                <span key={i + 8} style={cellStyle(hi(row.offset + 8 + i))}>{HEX2(b)}</span>
              ))}
            </td>
            <td style={{ ...TD, paddingLeft: '12px', whiteSpace: 'nowrap' }}>
              {row.ascii.split('').map((ch, i) => (
                <span key={i} style={asciiStyle(hi(row.offset + i))}>{ch}</span>
              ))}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

const TH = {
  fontSize: '12px', color: 'var(--color-muted)', fontWeight: 400,
  textAlign: 'left', padding: '4px 0', borderBottom: '1px solid var(--color-line)',
  whiteSpace: 'nowrap',
}
const TD = { padding: '0', verticalAlign: 'top', whiteSpace: 'nowrap' }
