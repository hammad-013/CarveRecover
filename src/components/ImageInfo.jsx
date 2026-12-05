import HashText from './HashText.jsx'
import { formatBytes } from '../lib/format.js'

function formatDate(iso) {
  if (!iso) return '—'
  try {
    const d = new Date(iso)
    const yyyy = d.getUTCFullYear()
    const mm   = String(d.getUTCMonth() + 1).padStart(2, '0')
    const dd   = String(d.getUTCDate()).padStart(2, '0')
    const hh   = String(d.getUTCHours()).padStart(2, '0')
    const min  = String(d.getUTCMinutes()).padStart(2, '0')
    const ss   = String(d.getUTCSeconds()).padStart(2, '0')
    return `${yyyy}-${mm}-${dd} ${hh}:${min}:${ss} UTC`
  } catch {
    return iso
  }
}

export default function ImageInfo({ image }) {
  if (!image) return null

  const rows = [
    {
      label: 'File name',
      value: <span style={{ fontSize: '13px' }}>{image.filename}</span>,
    },
    {
      label: 'Size',
      value: (
        <span style={{ fontSize: '13px' }}>
          {formatBytes(image.size_bytes)}{' '}
          <span style={{ color: 'var(--color-muted)' }}>
            ({image.size_bytes.toLocaleString()} bytes)
          </span>
        </span>
      ),
    },
    {
      label: 'SHA-256',
      value: <HashText hash={image.sha256_before} />,
    },
    {
      label: 'Uploaded at',
      value: <span style={{ fontSize: '13px' }}>{formatDate(image.uploaded_at)}</span>,
    },
  ]

  return (
    <table className="kv-table" aria-label="Image details">
      <tbody>
        {rows.map(({ label, value }) => (
          <tr key={label}>
            <td>{label}</td>
            <td>{value}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
