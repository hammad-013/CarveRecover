import { useState } from 'react'
import StatusLabel from '../components/StatusLabel.jsx'

const SCENARIOS = [
  {
    id: 'corrupt',
    tab: 'Valid vs Corrupted',
    subtitle: 'Why magic headers and footers alone cannot detect silent data corruption.',
    left: {
      title: 'Contiguous PNG',
      badge: 'PASS',
      status: 'valid',
      range: '0x0400 – 0x0443',
      size: '67 B',
      validator: 'CRC-32 ok',
      hash: 'Match',
      segments: [
        { label: 'IHDR', pct: 24, tone: 'valid' },
        { label: 'IDAT', pct: 52, tone: 'valid' },
        { label: 'IEND', pct: 24, tone: 'valid' },
      ],
      bytes: [
        { val: '89 50 4E 47', kind: 'magic', note: 'header' },
        { val: '0D 0A 1A 0A', kind: 'magic', note: '' },
        { val: '…', kind: 'plain', note: '' },
        { val: '49 44 41 54', kind: 'plain', note: 'IDAT' },
        { val: '78 9C 63', kind: 'ok', note: 'crc ok' },
        { val: '…', kind: 'plain', note: '' },
        { val: '49 45 4E 44 AE 42 60 82', kind: 'ok', note: 'footer' },
      ],
      verdict: 'Every chunk CRC-32 matches through IEND and SHA-256 matches the synthetic original.',
    },
    right: {
      title: 'Bit-flipped PNG',
      badge: 'FAIL',
      status: 'corrupt',
      range: '0x2000 – 0x2043',
      size: '67 B',
      validator: 'CRC mismatch',
      hash: 'Mismatch',
      segments: [
        { label: 'IHDR', pct: 24, tone: 'valid' },
        { label: 'IDAT ✗', pct: 52, tone: 'corrupt' },
        { label: 'IEND', pct: 24, tone: 'valid' },
      ],
      bytes: [
        { val: '89 50 4E 47', kind: 'magic', note: 'header' },
        { val: '0D 0A 1A 0A', kind: 'magic', note: '' },
        { val: '…', kind: 'plain', note: '' },
        { val: '49 44 41 54', kind: 'plain', note: 'IDAT' },
        { val: '78 9C FF', kind: 'bad', note: 'flipped' },
        { val: '…', kind: 'plain', note: '' },
        { val: '49 45 4E 44 AE 42 60 82', kind: 'ok', note: 'footer' },
      ],
      verdict: 'Header and footer both match, yet a single flipped byte in IDAT fails CRC-32 verification.',
    },
  },
  {
    id: 'fragmented',
    tab: 'Valid vs Fragmented',
    subtitle: 'How non-contiguous sector allocation limits header/footer carving.',
    left: {
      title: 'Contiguous JPEG',
      badge: 'PASS',
      status: 'valid',
      range: '0x1000 – 0x1800',
      size: '2.0 KB',
      validator: 'EOI reached',
      hash: 'Match',
      segments: [
        { label: 'SOI + APP0', pct: 24, tone: 'valid' },
        { label: 'Scan stream (contiguous)', pct: 58, tone: 'valid' },
        { label: 'EOI', pct: 18, tone: 'valid' },
      ],
      bytes: [
        { val: 'FF D8 FF E0', kind: 'magic', note: 'SOI' },
        { val: '4A 46 49 46', kind: 'plain', note: 'JFIF' },
        { val: '…', kind: 'plain', note: '' },
        { val: 'FF DA', kind: 'ok', note: 'SOS' },
        { val: '12 34 56', kind: 'plain', note: '' },
        { val: 'FF D9', kind: 'ok', note: 'EOI' },
      ],
      verdict: 'All clusters sit consecutively on disk; marker walk reaches FF D9 cleanly.',
    },
    right: {
      title: 'Fragmented JPEG',
      badge: 'FAIL',
      status: 'truncated',
      range: '0x4000 – 0x4800',
      size: '2.0 KB (partial)',
      validator: 'No EOI',
      hash: 'Mismatch',
      segments: [
        { label: 'Cluster 1', pct: 38, tone: 'truncated' },
        { label: 'Other data', pct: 38, tone: 'neutral' },
        { label: 'Cluster 2', pct: 24, tone: 'neutral' },
      ],
      bytes: [
        { val: 'FF D8 FF E0', kind: 'magic', note: 'SOI' },
        { val: 'FF DA', kind: 'plain', note: 'SOS' },
        { val: '12 34', kind: 'plain', note: '' },
        { val: '00 00 DE AD', kind: 'bad', note: 'gap' },
        { val: '…', kind: 'plain', note: '' },
        { val: '?? ??', kind: 'bad', note: 'missing EOI' },
      ],
      verdict: 'Without filesystem pointers, the carver reads unrelated gap data and cannot rejoin Cluster 2.',
    },
  },
  {
    id: 'falsepos',
    tab: 'Weak Footer & False Positive',
    subtitle: 'Distinguishing genuine files from missing footers or accidental magic matches.',
    left: {
      title: 'Missing footer (JPEG)',
      badge: 'WARN',
      status: 'size_guessed',
      range: '0x6000 – 0x6A00',
      size: '2.5 KB (cap)',
      validator: 'Footer missing',
      hash: 'Unknown',
      segments: [
        { label: 'Valid header', pct: 28, tone: 'size_guessed' },
        { label: 'Body (no EOI before limit)', pct: 72, tone: 'size_guessed' },
      ],
      bytes: [
        { val: 'FF D8 FF E0', kind: 'magic', note: 'SOI' },
        { val: '4A 46 49 46', kind: 'plain', note: 'JFIF' },
        { val: '…', kind: 'plain', note: '' },
        { val: 'EOF @ limit', kind: 'bad', note: 'capped' },
      ],
      verdict: 'Valid start structure, but no end marker was found before max_file_size; flagged as size_guessed.',
    },
    right: {
      title: 'Random magic hit',
      badge: 'REJECT',
      status: 'rejected',
      range: '0x8200 – 0x8264',
      size: '100 B',
      validator: 'Bad marker 0x00',
      hash: 'Skipped',
      segments: [
        { label: 'FF D8 FF', pct: 18, tone: 'rejected' },
        { label: 'Random non-JPEG bytes', pct: 82, tone: 'neutral' },
      ],
      bytes: [
        { val: 'FF D8 FF', kind: 'magic', note: 'coincidence' },
        { val: '00 41 9E 2B', kind: 'bad', note: 'invalid' },
        { val: '77 C4 09 …', kind: 'plain', note: 'noise' },
      ],
      verdict: 'Random bytes matched the 3-byte SOI pattern; first structural check immediately rejected it.',
    },
  },
]

const STATUS_GUIDE = [
  { status: 'valid',        desc: 'End marker found and full structural validation passed.' },
  { status: 'corrupt',      desc: 'Structure breaks partway through (bad CRC or invalid marker).' },
  { status: 'truncated',    desc: 'Header is valid but data cuts off before the expected footer.' },
  { status: 'size_guessed', desc: 'No footer found; extent capped at header size or scan limit.' },
  { status: 'rejected',     desc: 'False positive — magic bytes matched, first check failed.' },
]

const TONE_STYLE = {
  valid:        { bg: 'var(--color-valid)',        fg: '#ffffff' },
  corrupt:      { bg: 'var(--color-corrupt)',      fg: '#ffffff' },
  truncated:    { bg: 'var(--color-truncated)',    fg: '#ffffff' },
  size_guessed: { bg: 'var(--color-size-guessed)', fg: '#ffffff' },
  rejected:     { bg: 'var(--color-rejected)',     fg: '#ffffff' },
  neutral:      { bg: 'var(--color-hover)',        fg: 'var(--color-muted)' },
}

const BYTE_STYLE = {
  magic: { bg: 'rgba(59, 91, 122, 0.12)', border: 'rgba(59, 91, 122, 0.35)', color: 'var(--color-size-guessed)' },
  ok:    { bg: 'rgba(47, 111, 78, 0.12)', border: 'rgba(47, 111, 78, 0.35)', color: 'var(--color-valid)' },
  bad:   { bg: 'rgba(163, 58, 47, 0.12)', border: 'rgba(163, 58, 47, 0.4)',  color: 'var(--color-corrupt)' },
  plain: { bg: 'var(--color-paper)',      border: 'var(--color-line)',       color: 'var(--color-ink)' },
}

function CasePanel({ data }) {
  const accentColor = `var(--color-${data.status.replace('_', '-')})`
  return (
    <section style={{
      border: '1px solid var(--color-line)',
      borderTop: `3px solid ${accentColor}`,
      borderRadius: '8px',
      padding: '20px',
      background: 'var(--color-surface)',
      display: 'flex',
      flexDirection: 'column',
      gap: '16px',
    }}>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '10px' }}>
        <h2 style={{ margin: 0, fontSize: '15px', fontWeight: 600, color: 'var(--color-ink)' }}>
          {data.title}
        </h2>
        <StatusLabel status={data.status} />
      </div>

      {/* Disk cluster strip */}
      <div>
        <div style={{ fontSize: '11px', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.06em', color: 'var(--color-muted)', marginBottom: '6px' }}>
          On-disk layout
        </div>
        <div style={{
          display: 'flex',
          gap: '3px',
          height: '30px',
          width: '100%',
        }}>
          {data.segments.map((seg, idx) => {
            const t = TONE_STYLE[seg.tone] ?? TONE_STYLE.neutral
            return (
              <div
                key={idx}
                style={{
                  flex: `0 0 calc(${seg.pct}% - 2px)`,
                  background: t.bg,
                  color: t.fg,
                  borderRadius: '4px',
                  fontSize: '11px',
                  fontWeight: 600,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  overflow: 'hidden',
                  whiteSpace: 'nowrap',
                  padding: '0 6px',
                }}
              >
                {seg.label}
              </div>
            )
          })}
        </div>
      </div>

      {/* Byte evidence chips */}
      <div>
        <div style={{ fontSize: '11px', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.06em', color: 'var(--color-muted)', marginBottom: '6px' }}>
          Signature &amp; structure bytes
        </div>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '5px', alignItems: 'center' }}>
          {data.bytes.map((b, idx) => {
            const st = BYTE_STYLE[b.kind] ?? BYTE_STYLE.plain
            return (
              <span
                key={idx}
                title={b.note || undefined}
                className="mono"
                style={{
                  fontSize: '11.5px',
                  padding: '3px 7px',
                  borderRadius: '4px',
                  background: st.bg,
                  border: `1px solid ${st.border}`,
                  color: st.color,
                  fontWeight: b.kind === 'plain' ? 400 : 600,
                }}
              >
                {b.val}
              </span>
            )
          })}
        </div>
      </div>

      {/* Compact 2x2 metrics */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: '1fr 1fr',
        gap: '10px',
        padding: '12px',
        borderRadius: '6px',
        background: 'var(--color-paper)',
        border: '1px solid var(--color-line)',
      }}>
        {[
          ['Range', data.range, true],
          ['Size', data.size, false],
          ['Validator', data.validator, false],
          ['SHA-256', data.hash, false],
        ].map(([label, value, isMono]) => (
          <div key={label}>
            <div style={{ fontSize: '10.5px', color: 'var(--color-muted)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              {label}
            </div>
            <div className={isMono ? 'mono' : undefined} style={{ fontSize: '12.5px', fontWeight: 600, color: 'var(--color-ink)' }}>
              {value}
            </div>
          </div>
        ))}
      </div>

      {/* Verdict */}
      <p style={{ margin: 0, fontSize: '13px', color: 'var(--color-muted)', lineHeight: 1.5 }}>
        {data.verdict}
      </p>
    </section>
  )
}

export default function TestCases({ embedded = false }) {
  const [scenarioId, setScenarioId] = useState('corrupt')
  const [activeStatus, setActiveStatus] = useState('valid')
  const scenario = SCENARIOS.find(s => s.id === scenarioId) ?? SCENARIOS[0]
  const activeGuide = STATUS_GUIDE.find(s => s.status === activeStatus) ?? STATUS_GUIDE[0]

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
          {!embedded && <h1 className="page-title">Test cases</h1>}
          <p style={{ margin: embedded ? 0 : '4px 0 0', fontSize: '13px', color: 'var(--color-muted)' }}>
            {scenario.subtitle}
          </p>
        </div>

        <div
          role="tablist"
          aria-label="Test case comparison"
          style={{
            display: 'inline-flex',
            padding: '3px',
            background: 'var(--color-hover)',
            border: '1px solid var(--color-line)',
            borderRadius: '6px',
            gap: '2px',
            flexWrap: 'wrap',
          }}
        >
          {SCENARIOS.map(s => {
            const active = s.id === scenarioId
            return (
              <button
                key={s.id}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => setScenarioId(s.id)}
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
                {s.tab}
              </button>
            )
          })}
        </div>
      </div>

      {/* Side-by-side comparison */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))',
        gap: '18px',
      }}>
        <CasePanel data={scenario.left} />
        <CasePanel data={scenario.right} />
      </div>

      {/* Compact interactive status legend strip */}
      <div style={{
        marginTop: '24px',
        border: '1px solid var(--color-line)',
        borderRadius: '8px',
        padding: '14px 18px',
        background: 'var(--color-surface)',
        display: 'flex',
        flexDirection: 'column',
        gap: '10px',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
          <span style={{ fontSize: '11px', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.06em', color: 'var(--color-muted)', marginRight: '4px' }}>
            Statuses
          </span>
          {STATUS_GUIDE.map(g => {
            const active = g.status === activeStatus
            return (
              <button
                key={g.status}
                type="button"
                onClick={() => setActiveStatus(g.status)}
                style={{
                  border: `1px solid ${active ? 'var(--color-ink)' : 'var(--color-line)'}`,
                  background: active ? 'var(--color-hover)' : 'var(--color-paper)',
                  borderRadius: '99px',
                  padding: '3px 10px',
                  cursor: 'pointer',
                  display: 'inline-flex',
                  alignItems: 'center',
                }}
              >
                <StatusLabel status={g.status} />
              </button>
            )
          })}
        </div>
        <p style={{ margin: 0, fontSize: '13px', color: 'var(--color-muted)' }}>
          <strong style={{ color: 'var(--color-ink)' }}>{activeGuide.status.replace('_', ' ')}:</strong>{' '}
          {activeGuide.desc}
        </p>
      </div>
    </div>
  )
}
