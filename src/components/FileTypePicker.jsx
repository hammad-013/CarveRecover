export default function FileTypePicker({ fileTypes, selected, onChange }) {
  if (!fileTypes || fileTypes.length === 0) return null

  const groups = new Map()
  for (const ft of fileTypes) {
    if (!groups.has(ft.group)) groups.set(ft.group, [])
    groups.get(ft.group).push(ft)
  }

  function toggle(id) {
    const next = new Set(selected)
    if (next.has(id)) next.delete(id)
    else next.add(id)
    onChange(next)
  }

  function setGroup(group, checked) {
    const next = new Set(selected)
    for (const ft of groups.get(group)) {
      if (checked) next.add(ft.id)
      else next.delete(ft.id)
    }
    onChange(next)
  }

  return (
    <div>
      {[...groups.entries()].map(([group, types]) => (
        <div key={group} style={{ marginBottom: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px', marginBottom: '6px' }}>
            <span style={{ fontSize: '12px', color: 'var(--color-muted)', fontWeight: 400 }}>
              {group}
            </span>
            <button type="button" className="btn-plain" onClick={() => setGroup(group, true)}>
              all
            </button>
            <button type="button" className="btn-plain" onClick={() => setGroup(group, false)}>
              none
            </button>
          </div>

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px 20px' }}>
            {types.map(ft => (
              <label
                key={ft.id}
                style={{
                  display:    'inline-flex',
                  alignItems: 'center',
                  gap:        '5px',
                  fontSize:   '13px',
                  color:      'var(--color-ink)',
                  cursor:     'pointer',
                  userSelect: 'none',
                }}
              >
                <input
                  type="checkbox"
                  checked={selected.has(ft.id)}
                  onChange={() => toggle(ft.id)}
                  style={{ accentColor: 'var(--color-ink)', width: '13px', height: '13px' }}
                />
                {ft.label}
              </label>
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}
