import { useState } from 'react'

export default function HashText({ hash, label }) {
  const [copied, setCopied] = useState(false)

  function handleCopy() {
    if (!hash) return
    navigator.clipboard.writeText(hash).then(() => {
      setCopied(true)
      setTimeout(() => setCopied(false), 1500)
    })
  }

  if (!hash) {
    return (
      <span style={{ color: 'var(--color-muted)', fontSize: '13px' }}>
        {label ? `${label}: ` : ''}—
      </span>
    )
  }

  return (
    <span style={{ display: 'inline-flex', alignItems: 'baseline', gap: '8px', flexWrap: 'wrap' }}>
      {label && (
        <span style={{ fontSize: '13px', color: 'var(--color-muted)', flexShrink: 0 }}>
          {label}:
        </span>
      )}

      <button
        type="button"
        onClick={handleCopy}
        title="Click to copy"
        style={{
          fontFamily:  'ui-monospace, "Cascadia Code", "Source Code Pro", Menlo, Consolas, monospace',
          fontSize:    '13px',
          color:       'var(--color-ink)',
          background:  'transparent',
          border:      'none',
          padding:     0,
          cursor:      'pointer',
          wordBreak:   'break-all',
          textAlign:   'left',
        }}
      >
        {hash}
      </button>

      {copied && (
        <span style={{ fontSize: '12px', color: 'var(--color-muted)' }}>
          copied
        </span>
      )}
    </span>
  )
}
