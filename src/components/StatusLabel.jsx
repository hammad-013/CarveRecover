const STATUS_META = {
  valid:        { color: 'var(--color-valid)',        label: 'valid' },
  corrupt:      { color: 'var(--color-corrupt)',      label: 'corrupt' },
  truncated:    { color: 'var(--color-truncated)',    label: 'truncated' },
  size_guessed: { color: 'var(--color-size-guessed)', label: 'size guessed' },
  rejected:     { color: 'var(--color-rejected)',     label: 'rejected' },
}

export default function StatusLabel({ status }) {
  const meta = STATUS_META[status]

  if (!meta) {
    return <span style={{ fontSize: '13px', color: 'var(--color-muted)' }}>{status ?? '—'}</span>
  }

  return (
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
      <span
        aria-hidden="true"
        style={{
          display:         'inline-block',
          width:           '12px',
          height:          '12px',
          backgroundColor: meta.color,
          borderRadius:    '2px',
          flexShrink:      0,
        }}
      />
      <span style={{ fontSize: '13px', color: 'var(--color-ink)' }}>
        {meta.label}
      </span>
    </span>
  )
}
