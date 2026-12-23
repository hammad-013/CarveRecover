import { Link } from 'react-router-dom'
import StatusLabel from '../components/StatusLabel.jsx'

const FEATURES = [
  {
    num: '01',
    title: 'Raw byte carving',
    body: 'Scans disk images in overlapping 4 MB chunks across 29 file types, ignoring damaged or formatted file systems.',
  },
  {
    num: '02',
    title: 'Structural validation',
    body: 'Verifies PNG CRCs, JPEG markers, ZIP records, and incremental PDF endings instead of trusting magic headers alone.',
  },
  {
    num: '03',
    title: 'Integrity & isolation',
    body: 'Stores uploads read-only, hashes evidence before and after scanning, and keeps every analyst’s scans private.',
  },
]

const WORKFLOW = [
  { step: '01', label: 'Upload image', desc: 'Streamed read-only with SHA-256 baseline' },
  { step: '02', label: 'Scan signatures', desc: 'Header search with sector alignment' },
  { step: '03', label: 'Validate & carve', desc: 'Boundary walk, CRC checks, UUID output' },
  { step: '04', label: 'Verify & report', desc: 'Known-hash match, JSON / HTML export' },
]

const PREVIEW_SEGMENTS = [
  { left: '4%',  width: '14%', color: 'var(--color-valid)',        label: 'PNG · valid' },
  { left: '24%', width: '21%', color: 'var(--color-valid)',        label: 'JPEG · valid' },
  { left: '50%', width: '9%',  color: 'var(--color-corrupt)',      label: 'PNG · corrupt' },
  { left: '64%', width: '13%', color: 'var(--color-truncated)',    label: 'PDF · truncated' },
  { left: '83%', width: '11%', color: 'var(--color-size-guessed)', label: 'BMP · guessed' },
]

export default function Landing() {
  return (
    <div style={{ paddingTop: '56px', paddingBottom: '64px' }}>
      {/* Hero */}
      <section style={{ maxWidth: '720px' }}>

        <h1 style={{
          margin: '0 0 16px',
          fontSize: 'clamp(30px, 4.5vw, 44px)',
          fontWeight: 650,
          lineHeight: 1.12,
          letterSpacing: '-0.025em',
          color: 'var(--color-ink)',
        }}>
          Recover deleted files from raw disk bytes.
        </h1>

        <p style={{
          margin: '0 0 28px',
          fontSize: '16px',
          lineHeight: 1.6,
          color: 'var(--color-muted)',
          maxWidth: '60ch',
        }}>
          CarveRecover scans disk images for known magic numbers, validates each carved
          candidate’s internal structure, records SHA-256 digests, and produces clear
          forensic reports — all inside an isolated analyst workspace.
        </p>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
          <Link
            to="/signup"
            className="btn-primary"
            style={{ padding: '9px 18px', fontSize: '14px', textDecoration: 'none' }}
          >
            Create account
          </Link>
          <Link
            to="/login"
            className="btn-ghost"
            style={{ padding: '9px 18px', fontSize: '14px', textDecoration: 'none' }}
          >
            Sign in
          </Link>
          <Link
            to="/learn"
            style={{
              fontSize: '13.5px',
              color: 'var(--color-muted)',
              textDecoration: 'underline',
              textUnderlineOffset: '3px',
              marginLeft: '4px',
            }}
          >
            Explore diagrams &amp; test cases →
          </Link>
        </div>
      </section>

      {/* Subtle forensic disk-map preview */}
      <section
        aria-label="Example disk map preview"
        style={{
          marginTop: '48px',
          background: 'var(--color-surface)',
          border: '1px solid var(--color-line)',
          borderRadius: '8px',
          padding: '20px 22px',
        }}
      >
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '8px',
          marginBottom: '12px',
        }}>
          <span className="mono" style={{ fontSize: '12px', color: 'var(--color-ink)', fontWeight: 600 }}>
            evidence_sample.dd
          </span>
          <span className="mono" style={{ fontSize: '11.5px', color: 'var(--color-muted)' }}>
            20.0 MB · SHA-256 before === after:{' '}
            <span style={{ color: 'var(--color-valid)', fontWeight: 600 }}>match</span>
          </span>
        </div>

        <div style={{
          position: 'relative',
          height: '32px',
          borderRadius: '4px',
          border: '1px solid var(--color-line)',
          background: 'var(--color-paper)',
          overflow: 'hidden',
        }}>
          {PREVIEW_SEGMENTS.map(seg => (
            <div
              key={seg.label}
              title={seg.label}
              style={{
                position: 'absolute',
                top: '2px',
                bottom: '2px',
                left: seg.left,
                width: seg.width,
                background: seg.color,
                borderRadius: '2px',
                opacity: 0.9,
              }}
            />
          ))}
        </div>

        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '12px',
          marginTop: '12px',
        }}>
          <div style={{ display: 'flex', gap: '16px', flexWrap: 'wrap', fontSize: '12px' }}>
            <StatusLabel status="valid" />
            <StatusLabel status="corrupt" />
            <StatusLabel status="truncated" />
            <StatusLabel status="size_guessed" />
            <StatusLabel status="rejected" />
          </div>
          <span className="mono" style={{ fontSize: '11.5px', color: 'var(--color-muted)' }}>
            0x00000000 → 0x01400000
          </span>
        </div>
      </section>

      {/* Feature cards */}
      <section style={{
        marginTop: '40px',
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
        gap: '16px',
      }}>
        {FEATURES.map(f => (
          <div
            key={f.num}
            style={{
              background: 'var(--color-surface)',
              border: '1px solid var(--color-line)',
              borderRadius: '8px',
              padding: '22px',
            }}
          >
            <span className="mono" style={{ fontSize: '11.5px', color: 'var(--color-muted)' }}>
              {f.num}
            </span>
            <h2 style={{ margin: '6px 0 8px', fontSize: '15px', fontWeight: 600, color: 'var(--color-ink)' }}>
              {f.title}
            </h2>
            <p style={{ margin: 0, fontSize: '13.5px', color: 'var(--color-muted)', lineHeight: 1.55 }}>
              {f.body}
            </p>
          </div>
        ))}
      </section>

      {/* 4-step workflow strip */}
      <section style={{
        marginTop: '40px',
        borderTop: '1px solid var(--color-line)',
        paddingTop: '28px',
      }}>
        <p className="section-heading" style={{ marginBottom: '16px' }}>Workflow</p>
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
          gap: '16px',
        }}>
          {WORKFLOW.map(w => (
            <div key={w.step}>
              <div className="mono" style={{ fontSize: '11px', color: 'var(--color-size-guessed)', fontWeight: 600 }}>
                STEP {w.step}
              </div>
              <div style={{ fontSize: '14px', fontWeight: 600, color: 'var(--color-ink)', margin: '2px 0' }}>
                {w.label}
              </div>
              <div style={{ fontSize: '12.5px', color: 'var(--color-muted)' }}>
                {w.desc}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Safety footer note */}
      <footer style={{
        marginTop: '48px',
        paddingTop: '20px',
        borderTop: '1px solid var(--color-line)',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        flexWrap: 'wrap',
        gap: '12px',
        fontSize: '12px',
        color: 'var(--color-muted)',
      }}>
        <div style={{ display: 'flex', gap: '16px' }}>
          <Link to="/learn?tab=diagrams" style={{ color: 'var(--color-muted)', textDecoration: 'none' }}>
            Diagrams
          </Link>
          <Link to="/learn?tab=test-cases" style={{ color: 'var(--color-muted)', textDecoration: 'none' }}>
            Test cases
          </Link>
        </div>
      </footer>
    </div>
  )
}
