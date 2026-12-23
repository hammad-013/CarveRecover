import FileTypePicker from './FileTypePicker.jsx'

export default function ScanSettings({ fileTypes, values, onChange, onStart, disabled }) {
  const { selectedTypes, sectorAligned, maxFileSizeMb } = values

  function handleMaxSize(e) {
    const n = parseInt(e.target.value, 10)
    if (Number.isFinite(n)) onChange('maxFileSizeMb', Math.max(1, Math.min(100, n)))
  }

  return (
    <div>
      <div style={{ marginBottom: '24px' }}>
        <p className="section-heading" style={{ marginBottom: '12px' }}>File types</p>
        <FileTypePicker
          fileTypes={fileTypes}
          selected={selectedTypes}
          onChange={val => onChange('selectedTypes', val)}
        />
      </div>

      <div style={{ marginBottom: '24px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
        <p className="section-heading" style={{ marginBottom: '4px' }}>Scan options</p>

        <label style={{
          display:    'inline-flex',
          alignItems: 'center',
          gap:        '8px',
          fontSize:   '13px',
          color:      'var(--color-ink)',
          cursor:     'pointer',
          userSelect: 'none',
        }}>
          <input
            type="checkbox"
            checked={sectorAligned}
            onChange={e => onChange('sectorAligned', e.target.checked)}
            style={{ accentColor: 'var(--color-ink)', width: '13px', height: '13px' }}
          />
          Only accept offsets aligned to 512-byte sectors
        </label>

        <label style={{
          display:    'inline-flex',
          alignItems: 'center',
          gap:        '8px',
          fontSize:   '13px',
          color:      'var(--color-ink)',
        }}>
          Maximum file size
          <input
            type="number"
            min="1"
            max="100"
            value={maxFileSizeMb}
            onChange={handleMaxSize}
            style={{ width: '72px' }}
            aria-label="Maximum file size in megabytes"
          />
          <span style={{ color: 'var(--color-muted)' }}>MB</span>
        </label>
      </div>

      <button
        type="button"
        className="btn-primary"
        onClick={onStart}
        disabled={disabled}
        aria-disabled={disabled}
      >
        Start scan
      </button>

      {disabled && (
        <p style={{ marginTop: '8px', fontSize: '12px', color: 'var(--color-muted)' }}>
          {selectedTypes.size === 0
            ? 'Select at least one file type to enable scanning.'
            : 'Upload an image to enable scanning.'}
        </p>
      )}
    </div>
  )
}
