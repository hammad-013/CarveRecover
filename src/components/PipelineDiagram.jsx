// Sleek horizontal carving pipeline supporting both live activeStep and interactive selection.
import { PIPELINE_STEPS } from '../lib/pipelineSteps.js'

const INK = 'var(--color-ink)'
const MUTED = 'var(--color-muted)'
const LINE = 'var(--color-line)'
const SURFACE = 'var(--color-surface)'
const PAPER = 'var(--color-paper)'
const HOVER = 'var(--color-hover)'
const VALID = 'var(--color-valid)'
const ACCENT = 'var(--color-size-guessed)'

const SANS = { fontFamily: 'system-ui, -apple-system, sans-serif' }
const MONO = { fontFamily: 'ui-monospace, monospace' }

const W = 114
const H = 86
const GAP = 16
const X = i => 18 + i * (W + GAP)
const Y = 20

export default function PipelineDiagram({
  activeStep = null,
  selectedStep = null,
  onSelectStep = null,
}) {
  const interactive = typeof onSelectStep === 'function'
  const totalWidth = 36 + PIPELINE_STEPS.length * W + (PIPELINE_STEPS.length - 1) * GAP

  return (
    <div style={{ overflowX: 'auto' }}>
      <style>{`
        @keyframes carvePulse {
          0%, 100% { transform: scale(1); opacity: 1; }
          50% { transform: scale(1.015); opacity: 0.8; }
        }
      `}</style>
      <svg
        viewBox={`0 0 ${totalWidth} 126`}
        width="100%"
        role="img"
        aria-labelledby="pd-title pd-desc"
        style={{ maxWidth: totalWidth, minWidth: 720, display: 'block', margin: '0 auto' }}
      >
        <title id="pd-title">CarveRecover carving pipeline</title>
        <desc id="pd-desc">
          Seven sequential stages from hashing the image through scanning, end finding,
          carving, validation, hashing outputs, and report generation.
        </desc>
        <defs>
          <marker id="pd-arr" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto">
            <path d="M0,0.5 L5,3 L0,5.5 z" fill={MUTED} />
          </marker>
          <marker id="pd-arr-done" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto">
            <path d="M0,0.5 L5,3 L0,5.5 z" fill={VALID} />
          </marker>
        </defs>

        {PIPELINE_STEPS.map((s, i) => {
          const x = X(i)
          const isActive = activeStep === s.step
          const isSelected = selectedStep === s.step
          const isDone = activeStep != null && s.step < activeStep
          const isHighlighted = isActive || isSelected

          const stroke = isDone ? VALID : isActive ? INK : isSelected ? ACCENT : LINE
          const fill = isActive ? HOVER : isSelected ? PAPER : SURFACE
          const badgeFill = isDone ? VALID : isHighlighted ? (isSelected && !isActive ? ACCENT : INK) : PAPER
          const badgeText = (isDone || isHighlighted) ? SURFACE : MUTED

          return (
            <g
              key={s.step}
              aria-current={isActive ? 'step' : undefined}
              style={{ cursor: interactive ? 'pointer' : 'default' }}
              onClick={interactive ? () => onSelectStep(s.step) : undefined}
              role={interactive ? 'button' : undefined}
              tabIndex={interactive ? 0 : undefined}
              onKeyDown={interactive ? (ev) => {
                if (ev.key === 'Enter' || ev.key === ' ') {
                  ev.preventDefault()
                  onSelectStep(s.step)
                }
              } : undefined}
            >
              {/* Subtle card shadow */}
              <rect x={x + 1} y={Y + 3} width={W} height={H} rx={8} fill="rgba(26,26,26,0.035)" />
              {/* Card */}
              <rect
                x={x}
                y={Y}
                width={W}
                height={H}
                rx={8}
                fill={fill}
                stroke={stroke}
                strokeWidth={isHighlighted || isDone ? 1.75 : 1.15}
                style={isActive ? { animation: 'carvePulse 1.3s ease-in-out infinite', transformOrigin: `${x + W / 2}px ${Y + H / 2}px` } : undefined}
              />
              {/* Step badge circle */}
              <circle cx={x + W / 2} cy={Y + 23} r={11} fill={badgeFill} stroke={isDone || isHighlighted ? 'none' : LINE} strokeWidth={1} />
              <text
                x={x + W / 2}
                y={Y + 27}
                textAnchor="middle"
                style={{ ...MONO, fontSize: 10, fontWeight: 700, fill: badgeText }}
              >
                {isDone ? '✓' : `0${s.step}`}
              </text>

              <text
                x={x + W / 2}
                y={Y + 53}
                textAnchor="middle"
                style={{ ...SANS, fontSize: 12.5, fontWeight: 600, fill: isDone ? VALID : INK }}
              >
                {s.title}
              </text>
              <text
                x={x + W / 2}
                y={Y + 70}
                textAnchor="middle"
                style={{ ...SANS, fontSize: 10, fill: MUTED }}
              >
                {s.sub}
              </text>

              {i < PIPELINE_STEPS.length - 1 && (
                <line
                  x1={x + W + 2}
                  y1={Y + H / 2}
                  x2={x + W + GAP - 3}
                  y2={Y + H / 2}
                  stroke={isDone ? VALID : MUTED}
                  strokeWidth={isDone ? 1.5 : 1.15}
                  markerEnd={isDone ? 'url(#pd-arr-done)' : 'url(#pd-arr)'}
                />
              )}
            </g>
          )
        })}
      </svg>
    </div>
  )
}
