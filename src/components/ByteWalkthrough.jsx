// Visualizes a real 48-byte mini disk image progressing through steps 1–7.
// Offsets:
//   0x00–0x07 (8B)  : random/padding noise before file
//   0x08–0x0F (8B)  : PNG signature  89 50 4E 47 0D 0A 1A 0A
//   0x10–0x17 (8B)  : IHDR header    00 00 00 0D 49 48 44 52
//   0x18–0x1F (8B)  : IDAT snippet   00 00 00 04 49 44 41 54
//   0x20–0x27 (8B)  : IEND + CRC     49 45 4E 44 AE 42 60 82
//   0x28–0x2F (8B)  : trailing noise after file

const BYTES = [
  // 0x00: padding
  '00', 'A3', '00', '1F', '00', '00', '7E', '00',
  // 0x08: PNG magic header
  '89', '50', '4E', '47', '0D', '0A', '1A', '0A',
  // 0x10: IHDR length + type
  '00', '00', '00', '0D', '49', '48', '44', '52',
  // 0x18: IDAT chunk snippet
  '00', '00', '00', '04', '49', '44', '41', '54',
  // 0x20: IEND + CRC-32 footer
  '49', '45', '4E', '44', 'AE', '42', '60', '82',
  // 0x28: trailing bytes
  '00', 'CC', '00', '00', '91', '00', '00', 'FF',
]

const MAGIC_START = 8
const MAGIC_END = 15
const FILE_START = 8
const FILE_END = 39
const FOOTER_START = 32
const FOOTER_END = 39

const STEP_LEGEND = {
  1: 'Hashing all 48 bytes read-only to lock baseline SHA-256.',
  2: 'Scanning chunks — magic header matched at 0x08.',
  3: 'Walking forward from 0x08 — IEND footer matched at 0x20–0x27.',
  4: 'Copying [0x08, 0x28) (32 bytes) to a random UUID file.',
  5: 'Checking signature, IHDR length, IDAT and IEND CRC-32.',
  6: 'Hashing carved bytes (SHA-256 / SHA-512) and re-checking source.',
  7: 'Writing offsets, status, and digests to PostgreSQL and report.',
}

function byteStyle(idx, step) {
  const inMagic = idx >= MAGIC_START && idx <= MAGIC_END
  const inFile = idx >= FILE_START && idx <= FILE_END
  const inFooter = idx >= FOOTER_START && idx <= FOOTER_END

  const base = {
    background: 'var(--color-paper)',
    border: '1px solid var(--color-line)',
    color: 'var(--color-muted)',
    opacity: 1,
    transition: 'all 220ms ease',
  }

  if (step === 1) {
    return {
      ...base,
      background: 'rgba(59, 91, 122, 0.10)',
      border: '1px solid rgba(59, 91, 122, 0.35)',
      color: 'var(--color-size-guessed)',
    }
  }
  if (step === 2) {
    if (inMagic) {
      return {
        ...base,
        background: 'rgba(59, 91, 122, 0.18)',
        border: '1px solid var(--color-size-guessed)',
        color: 'var(--color-size-guessed)',
        fontWeight: 700,
      }
    }
    return { ...base, opacity: 0.45 }
  }
  if (step === 3) {
    if (inMagic) {
      return {
        ...base,
        background: 'rgba(59, 91, 122, 0.14)',
        border: '1px solid rgba(59, 91, 122, 0.5)',
        color: 'var(--color-size-guessed)',
        fontWeight: 600,
      }
    }
    if (inFooter) {
      return {
        ...base,
        background: 'rgba(47, 111, 78, 0.18)',
        border: '1px solid var(--color-valid)',
        color: 'var(--color-valid)',
        fontWeight: 700,
      }
    }
    if (inFile) {
      return {
        ...base,
        background: 'rgba(47, 111, 78, 0.06)',
        border: '1px solid rgba(47, 111, 78, 0.25)',
        color: 'var(--color-ink)',
      }
    }
    return { ...base, opacity: 0.3 }
  }
  if (step === 4) {
    if (inFile) {
      return {
        ...base,
        background: 'var(--color-surface)',
        border: '1px solid var(--color-ink)',
        color: 'var(--color-ink)',
        fontWeight: 600,
      }
    }
    return { ...base, opacity: 0.2 }
  }
  if (step === 5 || step === 6 || step === 7) {
    if (inFile) {
      return {
        ...base,
        background: 'rgba(47, 111, 78, 0.10)',
        border: '1px solid rgba(47, 111, 78, 0.45)',
        color: 'var(--color-valid)',
        fontWeight: inMagic || inFooter ? 700 : 500,
      }
    }
    return { ...base, opacity: 0.2 }
  }
  return base
}

function OutputPanel({ step }) {
  if (step === 1) {
    return (
      <div style={outBox}>
        <div style={outLabel}>Baseline hash</div>
        <div className="mono" style={{ fontSize: '12px', color: 'var(--color-size-guessed)', fontWeight: 600 }}>
          sha256_before: 9f2c8b…4a81
        </div>
        <div style={outSub}>48 bytes opened read-only (0444)</div>
      </div>
    )
  }
  if (step === 2) {
    return (
      <div style={outBox}>
        <div style={outLabel}>Header match</div>
        <div className="mono" style={{ fontSize: '12px', color: 'var(--color-size-guessed)', fontWeight: 600 }}>
          Hit(type=&quot;png&quot;, offset=0x08)
        </div>
        <div style={outSub}>Chunk overlap: longest_sig − 1 (7 B)</div>
      </div>
    )
  }
  if (step === 3) {
    return (
      <div style={outBox}>
        <div style={outLabel}>Boundary found</div>
        <div className="mono" style={{ fontSize: '12px', color: 'var(--color-valid)', fontWeight: 600 }}>
          [0x08, 0x28) → 32 bytes
        </div>
        <div style={outSub}>Matched IEND + CRC (49 45 4E 44 AE 42 60 82)</div>
      </div>
    )
  }
  if (step === 4) {
    return (
      <div style={outBox}>
        <div style={outLabel}>Carved output</div>
        <div className="mono" style={{ fontSize: '12px', color: 'var(--color-ink)', fontWeight: 600 }}>
          recovered/a3f9c1…0e82.bin
        </div>
        <div style={outSub}>32 B copied · source image untouched</div>
      </div>
    )
  }
  if (step === 5) {
    return (
      <div style={outBox}>
        <div style={outLabel}>Structural validation</div>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '2px' }}>
          {['PNG magic ✓', 'IHDR=13 ✓', 'IDAT CRC ✓', 'IEND CRC ✓'].map(t => (
            <span key={t} className="mono" style={{
              fontSize: '11px',
              padding: '2px 7px',
              borderRadius: '4px',
              background: 'rgba(47, 111, 78, 0.12)',
              color: 'var(--color-valid)',
              fontWeight: 600,
            }}>
              {t}
            </span>
          ))}
        </div>
        <div style={outSub}>Assigned status: <strong style={{ color: 'var(--color-valid)' }}>valid</strong></div>
      </div>
    )
  }
  if (step === 6) {
    return (
      <div style={outBox}>
        <div style={outLabel}>Evidence digests</div>
        <div className="mono" style={{ fontSize: '11.5px', color: 'var(--color-ink)' }}>
          SHA-256: <span style={{ color: 'var(--color-valid)', fontWeight: 600 }}>4b9e1d…7d12</span>
        </div>
        <div className="mono" style={{ fontSize: '11.5px', color: 'var(--color-ink)' }}>
          SHA-512: <span style={{ color: 'var(--color-valid)', fontWeight: 600 }}>c014a8…e8aa</span>
        </div>
        <div style={outSub}>Source before === after: <strong style={{ color: 'var(--color-valid)' }}>match</strong></div>
      </div>
    )
  }
  return (
    <div style={outBox}>
      <div style={outLabel}>Report &amp; audit record</div>
      <div className="mono" style={{ fontSize: '11px', color: 'var(--color-ink)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
        {`{"type":"png","start":8,"end":40,"status":"valid"}`}
      </div>
      <div style={outSub}>audit_log: scan_finish · JSON / HTML ready</div>
    </div>
  )
}

const outBox = {
  background: 'var(--color-paper)',
  border: '1px solid var(--color-line)',
  borderRadius: '6px',
  padding: '12px 14px',
  display: 'flex',
  flexDirection: 'column',
  gap: '4px',
  justifyContent: 'center',
  minHeight: '86px',
}

const outLabel = {
  fontSize: '10px',
  fontWeight: 600,
  textTransform: 'uppercase',
  letterSpacing: '0.06em',
  color: 'var(--color-muted)',
}

const outSub = {
  fontSize: '12px',
  color: 'var(--color-muted)',
  marginTop: '2px',
}

export default function ByteWalkthrough({ step = 1 }) {
  const rows = [0, 16, 32]

  return (
    <div style={{
      marginTop: '18px',
      border: '1px solid var(--color-line)',
      borderRadius: '8px',
      padding: '18px 20px',
      background: 'var(--color-surface)',
    }}>
      <style>{`
        @keyframes byteGlow {
          0%, 100% { filter: brightness(1); }
          50% { filter: brightness(0.92); }
        }
      `}</style>

      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        gap: '8px',
        marginBottom: '14px',
      }}>
        <span style={{
          fontSize: '11px',
          fontWeight: 600,
          textTransform: 'uppercase',
          letterSpacing: '0.06em',
          color: 'var(--color-muted)',
        }}>
          Live byte view · 48-byte sample image (PNG)
        </span>
        <span style={{ fontSize: '12px', color: 'var(--color-ink)' }}>
          {STEP_LEGEND[step]}
        </span>
      </div>

      <div style={{
        display: 'grid',
        gridTemplateColumns: 'minmax(0, 1.8fr) minmax(240px, 1fr)',
        gap: '16px',
        alignItems: 'stretch',
      }}>
        {/* 3x16 byte matrix */}
        <div style={{ overflowX: 'auto', display: 'flex', flexDirection: 'column', gap: '6px', justifyContent: 'center' }}>
          {rows.map(rowStart => (
            <div key={rowStart} style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <span className="mono" style={{
                fontSize: '11px',
                color: 'var(--color-muted)',
                width: '34px',
                flexShrink: 0,
              }}>
                0x{rowStart.toString(16).padStart(2, '0').toUpperCase()}
              </span>
              <div style={{ display: 'flex', gap: '4px', flexWrap: 'nowrap' }}>
                {BYTES.slice(rowStart, rowStart + 16).map((hex, i) => {
                  const idx = rowStart + i
                  const st = byteStyle(idx, step)
                  const tag = idx >= MAGIC_START && idx <= MAGIC_END
                    ? 'Magic header'
                    : idx >= FOOTER_START && idx <= FOOTER_END
                      ? 'IEND + CRC footer'
                      : idx >= FILE_START && idx <= FILE_END
                        ? 'PNG body'
                        : 'Unallocated bytes'
                  return (
                    <span
                      key={idx}
                      title={`0x${idx.toString(16).padStart(2, '0').toUpperCase()} — ${tag}`}
                      className="mono"
                      style={{
                        ...st,
                        animation: (step === 2 && idx >= MAGIC_START && idx <= MAGIC_END)
                          || (step === 3 && idx >= FOOTER_START && idx <= FOOTER_END)
                          ? 'byteGlow 1.1s ease-in-out infinite'
                          : undefined,
                        fontSize: '11px',
                        width: '26px',
                        height: '24px',
                        display: 'inline-flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        borderRadius: '3px',
                        flexShrink: 0,
                      }}
                    >
                      {hex}
                    </span>
                  )
                })}
              </div>
            </div>
          ))}
        </div>

        {/* Dynamic output readout */}
        <OutputPanel step={step} />
      </div>
    </div>
  )
}
