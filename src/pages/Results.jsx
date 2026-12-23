import { useState, useEffect, useRef } from 'react'
import { useParams }    from 'react-router-dom'
import { getScan, getImage, getCandidates, getEntropy, recoverCandidate, buildDownloadUrl } from '../api.js'
import { formatBytes, formatOffset } from '../lib/format.js'
import ProgressLine    from '../components/ProgressLine.jsx'
import PipelineDiagram from '../components/PipelineDiagram.jsx'
import DiskMap         from '../components/DiskMap.jsx'
import EntropyStrip    from '../components/EntropyStrip.jsx'
import CandidateTable  from '../components/CandidateTable.jsx'
import StatusLabel     from '../components/StatusLabel.jsx'
import HashText        from '../components/HashText.jsx'
import HexViewer       from '../components/HexViewer.jsx'
import ReportPanel     from '../components/ReportPanel.jsx'

const PREVIEW_MIME = {
  jpeg: 'image/jpeg',
  png:  'image/png',
  gif:  'image/gif',
  bmp:  'image/bmp',
  webp: 'image/webp',
}

// Helpers 

function Section({ children }) {
  return <div style={{ marginTop: '32px' }}>{children}</div>
}

function LoadingText({ text }) {
  return <p style={{ fontSize: '13px', color: 'var(--color-muted)', margin: 0 }}>{text}</p>
}

function ErrorText({ err }) {
  return (
    <p style={{ fontSize: '13px', color: 'var(--color-corrupt)', margin: 0 }}>
      {String(err?.detail ?? err)} ({err?.status ?? '—'})
    </p>
  )
}

function summarise(candidates) {
  const counts = { valid: 0, corrupt: 0, truncated: 0, size_guessed: 0, rejected: 0 }
  for (const c of candidates) {
    if (counts[c.status] !== undefined) counts[c.status]++
  }
  return counts
}

function activePipelineStep(scan) {
  if (!scan) return 1
  if (scan.status === 'finished') return 8
  const p = scan.progress ?? 0
  if (p < 0.05) return 1
  if (p < 0.7) return 2
  if (p < 0.85) return 3
  if (p < 0.95) return 5
  return 6
}

function resolveRecovered(c, recoveredMap) {
  const local = recoveredMap.get(c.id)
  if (local) return local
  if (c.recovered_id != null) {
    return { recovered_id: c.recovered_id, sha256: c.sha256, sha512: c.sha512 }
  }
  return null
}
 
export default function Results() {
  const { scanId } = useParams()
  const id = Number(scanId)

  const [scan,       setScan]      = useState(null)
  const [scanLoad,   setScanLoad]  = useState(true)
  const [scanErr,    setScanErr]   = useState(null)

  const [image,      setImage]     = useState(null)

  const [candidates,  setCandidates] = useState([])
  const [candLoad,    setCandLoad]   = useState(true)
  const [candErr,     setCandErr]    = useState(null)

  const [entropy,     setEntropy]   = useState(null)
  const [entLoad,     setEntLoad]   = useState(true)
  const [entErr,      setEntErr]    = useState(null)

  const [recoveredMap, setRecoveredMap] = useState(new Map())
  const [recoverErr,   setRecoverErr]   = useState(null)

  const [selectedId, setSelectedId] = useState(null)
  const [showRejected, setShowRejected] = useState(false)

  const intervalRef = useRef(null)

  useEffect(() => {
    let cancelled = false

    function fetchSubs() {
      getCandidates(id)
        .then(c => { if (!cancelled) { setCandidates(c); setCandErr(null); setCandLoad(false) } })
        .catch(e => { if (!cancelled) { setCandErr(e);   setCandLoad(false) } })

      getEntropy(id)
        .then(e => { if (!cancelled) { setEntropy(e);   setEntErr(null); setEntLoad(false) } })
        .catch(e => {
          if (!cancelled) {
            if (e?.status === 409) {
              setEntropy(null)
              setEntErr(null)
            } else {
              setEntErr(e)
            }
            setEntLoad(false)
          }
        })
    }

    async function load() {
      try {
        const s = await getScan(id)
        if (cancelled) return
        setScan(s)
        setScanLoad(false)

        getImage(s.image_id).then(img => { if (!cancelled) setImage(img) })

        fetchSubs()

        if (s.status === 'finished' || s.status === 'failed') return
      } catch (err) {
        if (!cancelled) { setScanErr(err); setScanLoad(false) }
        return
      }

      intervalRef.current = setInterval(async () => {
        try {
          const s = await getScan(id)
          if (cancelled) return
          setScan(s)
          fetchSubs()

          if (s.status === 'finished' || s.status === 'failed') {
            clearInterval(intervalRef.current)
            intervalRef.current = null
            getImage(s.image_id).then(img => { if (!cancelled) setImage(img) })
          }
        } catch {
        }
      }, 1000)
    }

    load()

    return () => {
      cancelled = true
      if (intervalRef.current) {
        clearInterval(intervalRef.current)
        intervalRef.current = null
      }
    }
  }, [id])

  async function handleRecover(candidateId) {
    setRecoverErr(null)
    try {
      const result = await recoverCandidate(candidateId)
      setRecoveredMap(prev => {
        const next = new Map(prev)
        next.set(candidateId, result)
        return next
      })
    } catch (err) {
      setRecoverErr(err)
    }
  }

  if (scanLoad) {
    return (
      <div style={{ paddingTop: '32px' }}>
        <LoadingText text="Loading scan…" />
      </div>
    )
  }
  if (scanErr) {
    return (
      <div style={{ paddingTop: '32px' }}>
        <ErrorText err={scanErr} />
      </div>
    )
  }

  const filename  = image?.filename ?? `image ${scan.image_id}`
  const imageSize = image?.size_bytes ?? scan.total_bytes ?? 1
  const counts    = summarise(candidates)
  const selected  = candidates.find(c => c.id === selectedId) ?? null

  const showIntegrity = image?.sha256_after != null
  const hashMatch     = image?.sha256_before === image?.sha256_after
  const rejectedTotal = scan.rejected_total ?? counts.rejected

  return (
    <div style={{ paddingTop: '32px', paddingBottom: '48px' }}>

      <div style={{ display: 'flex', alignItems: 'baseline', gap: '12px', flexWrap: 'wrap' }}>
        <h1 className="page-title">
          Scan {id} of {filename}
        </h1>
        <span style={{ fontSize: '13px', color: 'var(--color-muted)' }}>
          {scan.status}
        </span>
      </div>

      {(scan.status === 'running' || scan.status === 'finished' || scan.status === 'failed') && (
        <div style={{ marginTop: '10px' }}>
          <ProgressLine
            progress={scan.progress}
            bytesScanned={scan.bytes_scanned}
            totalBytes={scan.total_bytes}
            status={scan.status}
            error={scan.error}
          />
        </div>
      )}

      {scan.status === 'running' && (
        <Section>
          <p className="section-heading" style={{ marginBottom: '10px' }}>Pipeline progress</p>
          <PipelineDiagram activeStep={activePipelineStep(scan)} />
        </Section>
      )}

      <Section>
        <p className="section-heading" style={{ marginBottom: '10px' }}>Disk map</p>
        {candLoad ? (
          <LoadingText text="Loading candidates…" />
        ) : candErr ? (
          <ErrorText err={candErr} />
        ) : (
          <DiskMap
            candidates={candidates}
            imageSize={imageSize}
            selectedId={selectedId}
            onSelect={setSelectedId}
            bytesScanned={scan.status === 'running' ? scan.bytes_scanned : null}
            showRejected={showRejected}
            onToggleRejected={() => setShowRejected(v => !v)}
            rejectedTotal={rejectedTotal}
          />
        )}
      </Section>

      <Section>
        {entLoad ? (
          <LoadingText text="Loading entropy…" />
        ) : entErr ? (
          <ErrorText err={entErr} />
        ) : entropy && entropy.values.length > 0 ? (
          <EntropyStrip values={entropy.values} blockSize={entropy.block_size} />
        ) : (
          <p style={{ fontSize: '13px', color: 'var(--color-muted)', margin: 0 }}>
            No entropy data yet.
          </p>
        )}
      </Section>

      <Section>
        {candLoad ? (
          <LoadingText text="Loading summary…" />
        ) : candErr ? null : (
          <>
            <p style={{ fontSize: '13px', color: 'var(--color-ink)', margin: '0 0 4px' }}>
              {candidates.length} candidate{candidates.length !== 1 ? 's' : ''}:
              {' '}{counts.valid} valid,
              {' '}{counts.corrupt} corrupt,
              {' '}{counts.truncated} truncated,
              {' '}{counts.size_guessed} size guessed,
              {' '}{counts.rejected} rejected
              {rejectedTotal > counts.rejected && (
                <span style={{ color: 'var(--color-muted)' }}>
                  {' '}(showing {counts.rejected.toLocaleString()} of {rejectedTotal.toLocaleString()})
                </span>
              )}
            </p>

            {showIntegrity && (
              <p style={{ fontSize: '13px', margin: '4px 0 0' }}>
                Image SHA-256 before and after scan:{' '}
                {hashMatch ? (
                  <span style={{ color: 'var(--color-valid)' }}>match</span>
                ) : (
                  <span style={{ color: 'var(--color-corrupt)', fontWeight: 600 }}>MISMATCH</span>
                )}
              </p>
            )}
          </>
        )}
      </Section>

      <Section>
        <p className="section-heading" style={{ marginBottom: '10px' }}>Candidates</p>
        {recoverErr && (
          <p style={{ margin: '0 0 10px', fontSize: '13px', color: 'var(--color-corrupt)' }}>
            Recover failed: {String(recoverErr?.detail ?? recoverErr)} ({recoverErr?.status ?? '—'})
          </p>
        )}
        {candLoad ? (
          <LoadingText text="Loading candidates…" />
        ) : candErr ? (
          <ErrorText err={candErr} />
        ) : (
          <CandidateTable
            candidates={candidates}
            selectedId={selectedId}
            onSelect={setSelectedId}
            recoveredMap={recoveredMap}
            rejectedTotal={rejectedTotal}
            onRecover={handleRecover}
          />
        )}
      </Section>

      <Section>
        {candLoad ? (
          <LoadingText text="Loading candidates…" />
        ) : selected ? (
          <SelectedPanel
            candidate={selected}
            recovered={resolveRecovered(selected, recoveredMap)}
            imageId={scan.image_id}
            imageSize={imageSize}
          />
        ) : (
          <p style={{ fontSize: '13px', color: 'var(--color-muted)', margin: 0 }}>
            Select a candidate to see details.
          </p>
        )}
      </Section>

      <div style={{ marginTop: '32px', paddingTop: '32px', borderTop: '1px solid var(--color-line)' }}>
        <ReportPanel scanId={id} />
      </div>

    </div>
  )
}

function ImageThumbnail({ fileType, recoveredId }) {
  const [url, setUrl] = useState(null)
  const [failed, setFailed] = useState(false)
  const mime = PREVIEW_MIME[fileType]

  useEffect(() => {
    if (!mime || recoveredId == null) return
    let active = true
    let objectUrl = null

    fetch(buildDownloadUrl(recoveredId), { credentials: 'include' })
      .then(res => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        return res.arrayBuffer()
      })
      .then(buf => {
        if (!active) return
        objectUrl = URL.createObjectURL(new Blob([buf], { type: mime }))
        setUrl(objectUrl)
        setFailed(false)
      })
      .catch(() => {
        if (active) setFailed(true)
      })

    return () => {
      active = false
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [mime, recoveredId])

  if (!mime || recoveredId == null) return null
  if (failed) {
    return (
      <p style={{ margin: '0 0 16px', fontSize: '12px', color: 'var(--color-muted)' }}>
        Thumbnail preview unavailable.
      </p>
    )
  }
  if (!url) return null

  return (
    <div style={{ marginBottom: '16px' }}>
      <p className="section-heading" style={{ marginBottom: '6px' }}>Thumbnail preview</p>
      <div style={{
        display: 'inline-block',
        border: '1px solid var(--color-line)',
        borderRadius: '3px',
        padding: '6px',
        background: 'var(--color-surface)',
      }}>
        <img
          src={url}
          alt={`Recovered ${fileType} preview`}
          onError={() => setFailed(true)}
          style={{ display: 'block', maxWidth: '240px', maxHeight: '180px', objectFit: 'contain' }}
        />
      </div>
      <p style={{ margin: '4px 0 0', fontSize: '12px', color: 'var(--color-muted)' }}>
        Rendered client-side from validated image bytes; downloads remain application/octet-stream attachments.
      </p>
    </div>
  )
}

function HashVerifyBox({ actualHash }) {
  const [expected, setExpected] = useState('')
  const clean = expected.trim().toLowerCase()
  const actual = (actualHash || '').trim().toLowerCase()
  const isFullHex = /^[0-9a-f]{64}$/.test(clean)
  const matches = isFullHex && clean === actual

  return (
    <div style={{
      marginBottom: '16px',
      padding: '12px 14px',
      background: 'var(--color-paper)',
      border: '1px solid var(--color-line)',
      borderRadius: '6px',
      display: 'flex',
      flexDirection: 'column',
      gap: '6px',
    }}>
      <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--color-ink)' }}>
        Verify against known original SHA-256
      </label>
      <input
        type="text"
        value={expected}
        onChange={e => setExpected(e.target.value)}
        placeholder="Paste 64-character SHA-256 digest…"
        className="mono"
        style={{ width: '100%', fontSize: '12px', padding: '6px 8px' }}
      />
      {clean.length > 0 && (
        <div style={{ fontSize: '12.5px' }}>
          {!isFullHex ? (
            <span style={{ color: 'var(--color-muted)' }}>
              Enter a full 64-character hex SHA-256 hash ({clean.length}/64).
            </span>
          ) : matches ? (
            <span style={{ color: 'var(--color-valid)', fontWeight: 600 }}>
              ✓ MATCH — recovered bytes match the known original exactly.
            </span>
          ) : (
            <span style={{ color: 'var(--color-corrupt)', fontWeight: 600 }}>
              ✗ MISMATCH — recovered bytes differ from the provided hash.
            </span>
          )}
        </div>
      )}
    </div>
  )
}

function SelectedPanel({ candidate: c, recovered, imageId, imageSize }) {
  const rows = [
    { label: 'Type',         value: c.file_type },
    { label: 'Start offset', value: <span className="mono">{formatOffset(c.start_offset)}</span> },
    { label: 'End offset',   value: <span className="mono">{formatOffset(c.end_offset)}</span> },
    { label: 'Size',         value: formatBytes(c.size_bytes) },
    { label: 'Status',       value: <StatusLabel status={c.status} /> },
  ]

  return (
    <div>
      <p className="section-heading" style={{ marginBottom: '10px' }}>Candidate details</p>

      <table className="kv-table" style={{ marginBottom: '16px' }}>
        <tbody>
          {rows.map(({ label, value }) => (
            <tr key={label}>
              <td>{label}</td>
              <td style={{ fontSize: '13px' }}>{value}</td>
            </tr>
          ))}
          <tr>
            <td>SHA-256</td>
            <td><HashText hash={recovered?.sha256 ?? null} /></td>
          </tr>
          <tr>
            <td>SHA-512</td>
            <td><HashText hash={recovered?.sha512 ?? null} /></td>
          </tr>
        </tbody>
      </table>

      {recovered?.sha256 && (
        <HashVerifyBox key={c.id} actualHash={recovered.sha256} />
      )}

      {c.status === 'valid' && recovered?.recovered_id != null && (
        <ImageThumbnail fileType={c.file_type} recoveredId={recovered.recovered_id} />
      )}

      <div style={{
        border:       '1px solid var(--color-line)',
        borderRadius: '3px',
        padding:      '12px 16px',
        background:   'var(--color-surface)',
        overflowX:    'auto',
      }}>
        <HexViewer
          imageId={imageId}
          imageSize={imageSize}
          candidate={c}
        />
      </div>
    </div>
  )
}
