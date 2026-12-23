// Clean, interactive inline SVG system architecture diagram with node selection.
const INK = 'var(--color-ink)'
const MUTED = 'var(--color-muted)'
const LINE = 'var(--color-line)'
const SURFACE = 'var(--color-surface)'
const PAPER = 'var(--color-paper)'
const VALID = 'var(--color-valid)'
const ACCENT = 'var(--color-size-guessed)'

const SANS = { fontFamily: 'system-ui, -apple-system, sans-serif' }
const MONO = { fontFamily: 'ui-monospace, monospace' }

const NODES = [
  {
    id: 'frontend',
    x: 28, y: 112, w: 186, h: 88,
    tier: 'CLIENT',
    title: 'React Frontend',
    sub: 'Vite · Tailwind CSS',
    accent: INK,
    icon: 'browser',
  },
  {
    id: 'api',
    x: 314, y: 66, w: 236, h: 88,
    tier: 'APPLICATION',
    title: 'FastAPI Backend',
    sub: '/api/v1/* · Pydantic',
    subMono: true,
    accent: ACCENT,
    icon: 'server',
  },
  {
    id: 'engine',
    x: 314, y: 186, w: 236, h: 84,
    tier: null,
    title: 'Carving Engine',
    sub: 'Pure Python · 29 types',
    accent: VALID,
    icon: 'cpu',
  },
  {
    id: 'storage',
    x: 654, y: 66, w: 204, h: 88,
    tier: 'PERSISTENCE',
    title: 'Evidence Storage',
    sub: 'uploads/ (ro) · recovered/',
    subMono: true,
    accent: VALID,
    icon: 'disk',
  },
  {
    id: 'db',
    x: 654, y: 186, w: 204, h: 84,
    tier: null,
    title: 'PostgreSQL',
    sub: 'metadata · hashes · audit',
    accent: ACCENT,
    icon: 'db',
  },
]

const EDGES = [
  {
    id: 'fe-api',
    from: 'frontend', to: 'api',
    d: 'M214,148 L264,148 L264,110 L308,110',
    label: 'REST / JSON', lx: 264, ly: 98,
    color: INK,
    dashed: false,
  },
  {
    id: 'api-engine',
    from: 'api', to: 'engine',
    d: 'M432,154 L432,180',
    label: 'invoke', lx: 460, ly: 171,
    color: VALID,
    dashed: false,
  },
  {
    id: 'api-storage',
    from: 'api', to: 'storage',
    d: 'M550,110 L648,110',
    label: 'raw bytes', lx: 599, ly: 99,
    color: VALID,
    dashed: false,
  },
  {
    id: 'api-db',
    from: 'api', to: 'db',
    d: 'M550,126 L602,126 L602,228 L648,228',
    label: 'SQL', lx: 602, ly: 244,
    color: ACCENT,
    dashed: true,
  },
  {
    id: 'engine-storage',
    from: 'engine', to: 'storage',
    d: 'M550,214 L582,214 L582,126 L648,126',
    label: null, lx: 0, ly: 0,
    color: VALID,
    dashed: true,
  },
]

function Icon({ type, x, y, color }) {
  const s = { fill: 'none', stroke: color, strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' }
  if (type === 'browser') {
    return (
      <g transform={`translate(${x},${y})`}>
        <rect x="0" y="1" width="18" height="14" rx="2" {...s} />
        <line x1="0" y1="5.5" x2="18" y2="5.5" {...s} />
        <circle cx="3" cy="3.2" r="0.6" fill={color} />
        <circle cx="5.8" cy="3.2" r="0.6" fill={color} />
      </g>
    )
  }
  if (type === 'server') {
    return (
      <g transform={`translate(${x},${y})`}>
        <rect x="1" y="1" width="16" height="6" rx="1.5" {...s} />
        <rect x="1" y="9" width="16" height="6" rx="1.5" {...s} />
        <circle cx="4.5" cy="4" r="0.7" fill={color} />
        <circle cx="4.5" cy="12" r="0.7" fill={color} />
      </g>
    )
  }
  if (type === 'cpu') {
    return (
      <g transform={`translate(${x},${y})`}>
        <rect x="3" y="3" width="12" height="12" rx="1.5" {...s} />
        <rect x="6.5" y="6.5" width="5" height="5" rx="0.5" {...s} />
        <line x1="6.5" y1="0.5" x2="6.5" y2="3" {...s} />
        <line x1="11.5" y1="0.5" x2="11.5" y2="3" {...s} />
        <line x1="6.5" y1="15" x2="6.5" y2="17.5" {...s} />
        <line x1="11.5" y1="15" x2="11.5" y2="17.5" {...s} />
      </g>
    )
  }
  if (type === 'disk') {
    return (
      <g transform={`translate(${x},${y})`}>
        <rect x="1" y="2" width="16" height="12" rx="2" {...s} />
        <line x1="1" y1="9.5" x2="17" y2="9.5" {...s} />
        <circle cx="13.5" cy="11.8" r="0.8" fill={color} />
      </g>
    )
  }
  return (
    <g transform={`translate(${x},${y})`}>
      <ellipse cx="9" cy="3.5" rx="7" ry="2.5" {...s} />
      <path d="M2,3.5 L2,12.5 C2,13.9 5.1,15 9,15 C12.9,15 16,13.9 16,12.5 L16,3.5" {...s} />
      <path d="M2,8 C2,9.4 5.1,10.5 9,10.5 C12.9,10.5 16,9.4 16,8" {...s} />
    </g>
  )
}

export default function BlockDiagram({ selectedId = null, onSelect = null }) {
  const interactive = typeof onSelect === 'function'
  const hasSelection = selectedId != null

  function edgeActive(e) {
    if (!hasSelection) return true
    return e.from === selectedId || e.to === selectedId
  }

  return (
    <div style={{ overflowX: 'auto' }}>
      <style>{`
        @keyframes carveDash {
          to { stroke-dashoffset: -16; }
        }
        .bd-node {
          transition: opacity 160ms ease, transform 160ms ease;
        }
      `}</style>
      <svg
        viewBox="0 0 886 296"
        width="100%"
        role="img"
        aria-labelledby="bd-title bd-desc"
        style={{ maxWidth: 886, minWidth: 660, display: 'block', margin: '0 auto' }}
      >
        <title id="bd-title">CarveRecover system block diagram</title>
        <desc id="bd-desc">
          Interactive system architecture showing React frontend, FastAPI backend,
          pure-Python carving engine, read-only evidence storage, and PostgreSQL metadata database.
        </desc>
        <defs>
          <pattern id="bd-dots" width="18" height="18" patternUnits="userSpaceOnUse">
            <circle cx="2" cy="2" r="0.85" fill={LINE} />
          </pattern>
          <marker id="bd-arr-ink" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto">
            <path d="M0,0.5 L5,3 L0,5.5 z" fill={INK} />
          </marker>
          <marker id="bd-arr-valid" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto">
            <path d="M0,0.5 L5,3 L0,5.5 z" fill={VALID} />
          </marker>
          <marker id="bd-arr-accent" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto">
            <path d="M0,0.5 L5,3 L0,5.5 z" fill={ACCENT} />
          </marker>
        </defs>

        {/* Subtle drafting grid backdrop */}
        <rect x="6" y="6" width="874" height="284" rx="10" fill={PAPER} stroke={LINE} strokeWidth="1" />
        <rect x="6" y="6" width="874" height="284" rx="10" fill="url(#bd-dots)" opacity="0.7" />

        {/* Tier headers */}
        <text x={28} y={36} style={{ ...SANS, fontSize: 10.5, fontWeight: 700, fill: MUTED, letterSpacing: '0.08em' }}>
          CLIENT
        </text>
        <text x={314} y={36} style={{ ...SANS, fontSize: 10.5, fontWeight: 700, fill: MUTED, letterSpacing: '0.08em' }}>
          API &amp; CARVING ENGINE
        </text>
        <text x={654} y={36} style={{ ...SANS, fontSize: 10.5, fontWeight: 700, fill: MUTED, letterSpacing: '0.08em' }}>
          PERSISTENCE
        </text>

        {/* Edges */}
        {EDGES.map(e => {
          const active = edgeActive(e)
          const marker = e.color === VALID
            ? 'url(#bd-arr-valid)'
            : e.color === ACCENT
              ? 'url(#bd-arr-accent)'
              : 'url(#bd-arr-ink)'
          return (
            <g key={e.id} opacity={active ? 1 : 0.2} style={{ transition: 'opacity 160ms ease' }}>
              <path
                d={e.d}
                fill="none"
                stroke={e.color}
                strokeWidth={hasSelection && active ? 2 : 1.5}
                strokeDasharray={e.dashed ? '4 4' : undefined}
                markerEnd={marker}
                style={hasSelection && active && e.dashed ? { animation: 'carveDash 1s linear infinite' } : undefined}
              />
              {e.label && (
                <text
                  x={e.lx}
                  y={e.ly}
                  textAnchor="middle"
                  style={{ ...MONO, fontSize: 9.5, fontWeight: 500, fill: active && hasSelection ? e.color : MUTED }}
                >
                  {e.label}
                </text>
              )}
            </g>
          )
        })}

        {/* Nodes */}
        {NODES.map(n => {
          const isSelected = selectedId === n.id
          const dimmed = hasSelection && !isSelected && !EDGES.some(e =>
            (e.from === selectedId && e.to === n.id) || (e.to === selectedId && e.from === n.id)
          )
          return (
            <g
              key={n.id}
              className="bd-node"
              opacity={dimmed ? 0.45 : 1}
              style={{ cursor: interactive ? 'pointer' : 'default' }}
              onClick={interactive ? () => onSelect(n.id) : undefined}
              role={interactive ? 'button' : undefined}
              tabIndex={interactive ? 0 : undefined}
              aria-pressed={interactive ? isSelected : undefined}
              onKeyDown={interactive ? (ev) => {
                if (ev.key === 'Enter' || ev.key === ' ') {
                  ev.preventDefault()
                  onSelect(n.id)
                }
              } : undefined}
            >
              {/* Soft depth card */}
              <rect
                x={n.x + 1}
                y={n.y + 3}
                width={n.w}
                height={n.h}
                rx={8}
                fill="rgba(26,26,26,0.04)"
              />
              <rect
                x={n.x}
                y={n.y}
                width={n.w}
                height={n.h}
                rx={8}
                fill={SURFACE}
                stroke={isSelected ? n.accent : LINE}
                strokeWidth={isSelected ? 2 : 1.25}
              />
              {/* Top accent bar */}
              <rect
                x={n.x + 14}
                y={n.y}
                width={36}
                height={3}
                rx={1.5}
                fill={isSelected ? n.accent : LINE}
              />
              {/* Icon chip */}
              <rect
                x={n.x + 14}
                y={n.y + 18}
                width={30}
                height={30}
                rx={6}
                fill={PAPER}
                stroke={LINE}
                strokeWidth={1}
              />
              <Icon type={n.icon} x={n.x + 20} y={n.y + 24} color={isSelected ? n.accent : MUTED} />

              <text
                x={n.x + 54}
                y={n.y + 37}
                style={{ ...SANS, fontSize: 13.5, fontWeight: 600, fill: INK }}
              >
                {n.title}
              </text>
              <text
                x={n.x + 14}
                y={n.y + n.h - 16}
                style={{ ...(n.subMono ? MONO : SANS), fontSize: 11, fill: MUTED }}
              >
                {n.sub}
              </text>
            </g>
          )
        })}
      </svg>

      {/* Subtle edge legend */}
      <div style={{
        display: 'flex',
        justifyContent: 'center',
        gap: '20px',
        flexWrap: 'wrap',
        marginTop: '12px',
        fontSize: '12px',
        color: 'var(--color-muted)',
      }}>
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
          <span style={{ width: '18px', height: '2px', background: 'var(--color-ink)', display: 'inline-block' }} />
          REST / JSON
        </span>
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
          <span style={{ width: '18px', height: '2px', background: 'var(--color-valid)', display: 'inline-block' }} />
          Raw evidence bytes
        </span>
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
          <span style={{ width: '18px', height: '0', borderTop: '2px dashed var(--color-size-guessed)', display: 'inline-block' }} />
          Metadata only (no file bytes)
        </span>
      </div>
    </div>
  )
}
