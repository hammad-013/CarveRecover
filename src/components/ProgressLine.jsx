import { formatBytes } from '../lib/format.js'

// progress: 0..1. bytesScanned/totalBytes drive the text; status adds a suffix.
export default function ProgressLine({ progress, bytesScanned, totalBytes, status, error }) {
  const p = Math.max(0, Math.min(1, progress ?? 0))
  const pct = Math.round(p * 100)

  const scanned = bytesScanned != null ? formatBytes(bytesScanned) : null
  const total = totalBytes != null ? formatBytes(totalBytes) : null
  const suffix = status === 'finished'
    ? ' — finished'
    : status === 'failed'
      ? ` — failed: ${String(error ?? 'scan failed')}`
      : ''

  return (
    <div style={{ width: '100%' }}>
      <div
        role="progressbar"
        aria-valuenow={pct}
        aria-valuemin={0}
        aria-valuemax={100}
        style={{ width: '100%', height: '2px', backgroundColor: 'var(--color-line)' }}
      >
        <div style={{ height: '100%', width: `${pct}%`, backgroundColor: 'var(--color-ink)' }} />
      </div>
      <p style={{ margin: '6px 0 0', fontSize: '13px', color: 'var(--color-muted)' }}>
        {scanned && total ? `${scanned} of ${total} scanned` : `${pct}% scanned`}{suffix}
      </p>
    </div>
  )
}
