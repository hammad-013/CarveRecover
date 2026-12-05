export default function EntropyStrip({ values, blockSize }) {
  if (!values || values.length === 0) return null

  return (
    <div>
      <div
        role="img"
        aria-label="Entropy heatmap"
        style={{
          display:  'flex',
          width:    '100%',
          height:   '12px',
          overflow: 'hidden',
        }}
      >
        {values.map((v, i) => {
          const clamped = Math.max(0, Math.min(8, v))
          const gray = Math.round(255 - (clamped / 8) * (255 - 26))
          return (
            <div
              key={i}
              style={{
                flex:            '1 0 0',
                height:          '100%',
                backgroundColor: `rgb(${gray},${gray},${gray})`,
                minWidth:        0,
              }}
            />
          )
        })}
      </div>

      <p style={{
        margin:    '4px 0 0',
        fontSize:  '12px',
        color:     'var(--color-muted)',
      }}>
        Entropy per block, 0 to 8 bits per byte. A hint only, not proof of file type.
      </p>
    </div>
  )
}
