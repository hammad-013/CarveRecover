export default function ProgressLine({ progress }) {
  const pct = Math.max(0, Math.min(1, progress ?? 0)) * 100

  return (
    <div
      role="progressbar"
      aria-valuenow={Math.round(pct)}
      aria-valuemin={0}
      aria-valuemax={100}
      style={{
        width:           '100%',
        height:          '2px',
        backgroundColor: 'var(--color-line)',
      }}
    >
      <div
        style={{
          height:          '100%',
          width:           `${pct}%`,
          backgroundColor: 'var(--color-ink)',
          transition:      'width 200ms linear',
        }}
      />
    </div>
  )
}
