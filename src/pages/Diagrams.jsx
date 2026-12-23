import { useEffect, useState } from 'react'
import BlockDiagram from '../components/BlockDiagram.jsx'
import PipelineDiagram from '../components/PipelineDiagram.jsx'
import ByteWalkthrough from '../components/ByteWalkthrough.jsx'
import { PIPELINE_STEPS } from '../lib/pipelineSteps.js'

const TABS = [
  { id: 'architecture', label: 'Architecture' },
  { id: 'pipeline', label: 'Carving pipeline' },
]

const ARCH_INFO = {
  frontend: {
    title: 'React Frontend',
    layer: 'Presentation',
    tech: 'React 19 · Vite · Tailwind CSS',
    summary: 'Analyst workspace for uploading disk images, configuring scans, inspecting disk maps, entropy strips, hex bytes, and downloading reports.',
    items: ['Disk map & entropy strip', 'Byte-level hex viewer', 'Test-case comparison lab'],
  },
  api: {
    title: 'FastAPI Backend',
    layer: 'Application API',
    tech: 'Python · FastAPI · Pydantic',
    summary: 'Validates every request, streams uploads to disk with size caps, schedules background scans, and serves structured JSON or attachment downloads.',
    items: ['10+ documented REST endpoints', 'Content-Length & range guards', 'Audit logging on every action'],
  },
  engine: {
    title: 'Carving Engine',
    layer: 'Core Processing',
    tech: 'Pure Python (stdlib only)',
    summary: 'Ignores the filesystem completely and carves files directly from raw bytes using overlapping chunk scans, boundary finders, and structural checks.',
    items: ['29 user-visible file types', '5 candidate status labels', 'Timeout & candidate caps'],
  },
  storage: {
    title: 'Evidence Storage',
    layer: 'Filesystem Persistence',
    tech: 'Local disk (UUID naming)',
    summary: 'Holds raw uploaded images as read-only files (0444) and carved outputs under random hex names. User filenames are never used for paths.',
    items: ['uploads/ kept read-only', 'recovered/ served as attachment', 'Path-traversal regex guards'],
  },
  db: {
    title: 'PostgreSQL',
    layer: 'Metadata Persistence',
    tech: 'SQLAlchemy · Alembic',
    summary: 'Tracks image hashes, scan settings, candidate offsets, validation statuses, recovered file digests, and the immutable audit log.',
    items: ['Zero file contents stored in DB', 'SHA-256 before/after records', 'Versioned Alembic migrations'],
  },
}

function InspectorCard({ eyebrow, title, tech, summary, chips = [], io = null }) {
  return (
    <div style={{
      marginTop: '18px',
      border: '1px solid var(--color-line)',
      borderRadius: '8px',
      padding: '20px 24px',
      background: 'var(--color-surface)',
      display: 'grid',
      gridTemplateColumns: 'minmax(0, 1.5fr) minmax(220px, 1fr)',
      gap: '24px',
      alignItems: 'center',
    }}>
      <div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '6px', flexWrap: 'wrap' }}>
          <span style={{
            fontSize: '11px',
            fontWeight: 600,
            textTransform: 'uppercase',
            letterSpacing: '0.06em',
            color: 'var(--color-size-guessed)',
          }}>
            {eyebrow}
          </span>
          {tech && (
            <span className="mono" style={{
              fontSize: '11px',
              color: 'var(--color-muted)',
              background: 'var(--color-paper)',
              border: '1px solid var(--color-line)',
              borderRadius: '4px',
              padding: '1px 7px',
            }}>
              {tech}
            </span>
          )}
        </div>
        <h2 style={{ margin: '0 0 6px', fontSize: '16px', fontWeight: 600, color: 'var(--color-ink)' }}>
          {title}
        </h2>
        <p style={{ margin: 0, fontSize: '13px', color: 'var(--color-muted)', lineHeight: 1.55 }}>
          {summary}
        </p>
      </div>

      {io ? (
        <div style={{
          background: 'var(--color-paper)',
          border: '1px solid var(--color-line)',
          borderRadius: '6px',
          padding: '12px 14px',
          display: 'flex',
          flexDirection: 'column',
          gap: '8px',
        }}>
          <div>
            <div style={{ fontSize: '10px', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.06em', color: 'var(--color-muted)' }}>Input</div>
            <div className="mono" style={{ fontSize: '12px', color: 'var(--color-ink)' }}>{io.input}</div>
          </div>
          <div style={{ height: '1px', background: 'var(--color-line)' }} />
          <div>
            <div style={{ fontSize: '10px', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.06em', color: 'var(--color-muted)' }}>Output</div>
            <div className="mono" style={{ fontSize: '12px', color: 'var(--color-valid)', fontWeight: 600 }}>{io.output}</div>
          </div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
          {chips.map(c => (
            <div
              key={c}
              style={{
                fontSize: '12.5px',
                color: 'var(--color-ink)',
                background: 'var(--color-paper)',
                border: '1px solid var(--color-line)',
                borderRadius: '5px',
                padding: '6px 10px',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
              }}
            >
              <span style={{ width: '6px', height: '6px', borderRadius: '99px', background: 'var(--color-valid)', flexShrink: 0 }} />
              {c}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export default function Diagrams({ embedded = false }) {
  const [tab, setTab] = useState('architecture')
  const [selectedNode, setSelectedNode] = useState('api')
  const [selectedStep, setSelectedStep] = useState(2)
  const [playing, setPlaying] = useState(false)

  useEffect(() => {
    if (!playing || tab !== 'pipeline') return
    const timer = setInterval(() => {
      setSelectedStep(prev => {
        if (prev >= PIPELINE_STEPS.length) {
          setPlaying(false)
          return prev
        }
        return prev + 1
      })
    }, 1100)
    return () => clearInterval(timer)
  }, [playing, tab])

  const nodeInfo = ARCH_INFO[selectedNode] ?? ARCH_INFO.api
  const stepInfo = PIPELINE_STEPS.find(s => s.step === selectedStep) ?? PIPELINE_STEPS[0]

  function handleTogglePlay() {
    if (playing) {
      setPlaying(false)
      return
    }
    if (selectedStep >= PIPELINE_STEPS.length) setSelectedStep(1)
    setPlaying(true)
  }

  return (
    <div style={embedded ? undefined : { paddingTop: '32px', paddingBottom: '56px' }}>
      <div style={{
        display: 'flex',
        alignItems: 'flex-end',
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        gap: '16px',
        marginBottom: '20px',
      }}>
        <div>
          {!embedded && <h1 className="page-title">System diagrams</h1>}
          <p style={{ margin: embedded ? 0 : '4px 0 0', fontSize: '13px', color: 'var(--color-muted)' }}>
            {tab === 'architecture'
              ? 'Click any component to inspect its layer, stack, and security boundary.'
              : 'Click any stage or play the walkthrough to trace a disk image end to end.'}
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
          {tab === 'pipeline' && (
            <button
              type="button"
              className="btn-ghost"
              onClick={handleTogglePlay}
              style={{ fontSize: '12.5px' }}
            >
              {playing ? 'Pause' : 'Play walkthrough'}
            </button>
          )}
          <div
            role="tablist"
            aria-label="Diagram view"
            style={{
              display: 'inline-flex',
              padding: '3px',
              background: 'var(--color-hover)',
              border: '1px solid var(--color-line)',
              borderRadius: '6px',
              gap: '2px',
            }}
          >
            {TABS.map(t => {
              const active = tab === t.id
              return (
                <button
                  key={t.id}
                  type="button"
                  role="tab"
                  aria-selected={active}
                  onClick={() => { setTab(t.id); setPlaying(false) }}
                  style={{
                    border: 'none',
                    borderRadius: '4px',
                    padding: '5px 12px',
                    fontSize: '12.5px',
                    fontWeight: active ? 600 : 400,
                    cursor: 'pointer',
                    background: active ? 'var(--color-surface)' : 'transparent',
                    color: active ? 'var(--color-ink)' : 'var(--color-muted)',
                    boxShadow: active ? '0 1px 2px rgba(0,0,0,0.06)' : 'none',
                  }}
                >
                  {t.label}
                </button>
              )
            })}
          </div>
        </div>
      </div>

      <div style={{
        border: '1px solid var(--color-line)',
        borderRadius: '8px',
        padding: tab === 'architecture' ? '20px' : '28px 20px',
        background: 'var(--color-surface)',
      }}>
        {tab === 'pipeline' && <ByteWalkthrough step={selectedStep} />}

      {tab === 'architecture' ? (
          <BlockDiagram
            selectedId={selectedNode}
            onSelect={id => setSelectedNode(id)}
          />
        ) : (
          <PipelineDiagram
            activeStep={playing ? selectedStep : null}
            selectedStep={selectedStep}
            onSelectStep={step => { setPlaying(false); setSelectedStep(step) }}
          />
        )}
      </div>

      {tab === 'pipeline' && <ByteWalkthrough step={selectedStep} />}

      {tab === 'architecture' ? (
        <InspectorCard
          eyebrow={nodeInfo.layer}
          title={nodeInfo.title}
          tech={nodeInfo.tech}
          summary={nodeInfo.summary}
          chips={nodeInfo.items}
        />
      ) : (
        <InspectorCard
          eyebrow={`Step 0${stepInfo.step} · ${stepInfo.stage}`}
          title={stepInfo.title}
          summary={stepInfo.detail}
          io={{ input: stepInfo.input, output: stepInfo.output }}
        />
      )}
    </div>
  )
}
