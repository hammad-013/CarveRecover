import { useState, useEffect, useRef } from 'react'
import { useParams }    from 'react-router-dom'
import { getScan, getImage, getCandidates, getEntropy, recoverCandidate } from '../api.js'
import { formatBytes, formatOffset } from '../lib/format.js'
import ProgressLine    from '../components/ProgressLine.jsx'
import DiskMap         from '../components/DiskMap.jsx'
import EntropyStrip    from '../components/EntropyStrip.jsx'
import CandidateTable  from '../components/CandidateTable.jsx'
import StatusLabel     from '../components/StatusLabel.jsx'
import HashText        from '../components/HashText.jsx'
import HexViewer       from '../components/HexViewer.jsx'
import ReportPanel     from '../components/ReportPanel.jsx'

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

  const [selectedId, setSelectedId] = useState(null)

  const intervalRef = useRef(null)

  function fetchSubs(cancelled) {
    getCandidates(id)
      .then(c => { if (!cancelled) { setCandidates(c); setCandErr(null); setCandLoad(false) } })
      .catch(e => { if (!cancelled) { setCandErr(e);   setCandLoad(false) } })

    getEntropy(id)
      .then(e => { if (!cancelled) { setEntropy(e);   setEntErr(null); setEntLoad(false) } })
      .catch(e => { if (!cancelled) { setEntErr(e);   setEntLoad(false) } })
  }

  useEffect(() => {
    let cancelled = false

    async function load() {
      try {
        const s = await getScan(id)
        if (cancelled) return
        setScan(s)
        setScanLoad(false)

        getImage(s.image_id).then(img => { if (!cancelled) setImage(img) })

        fetchSubs(cancelled)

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
          fetchSubs(cancelled)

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
    try {
      const result = await recoverCandidate(candidateId)
      setRecoveredMap(prev => {
        const next = new Map(prev)
        next.set(candidateId, result)
        return next
      })
    } catch {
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

      {(scan.status === 'running' || scan.status === 'finished') && (
        <div style={{ marginTop: '10px' }}>
          <ProgressLine progress={scan.progress} />
          <p style={{ margin: '6px 0 0', fontSize: '13px', color: 'var(--color-muted)' }}>
            {scan.status === 'finished'
              ? 'Scan complete'
              : `${formatBytes(scan.bytes_scanned)} of ${formatBytes(scan.total_bytes)} scanned`}
          </p>
        </div>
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
            recovered={recoveredMap.get(selected.id)}
            imageId={scan.image_id}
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

function SelectedPanel({ candidate: c, recovered, imageId }) {
  const rows = [
    { label: 'Type',         value: c.file_type },
    { label: 'Start offset', value: formatOffset(c.start_offset) },
    { label: 'End offset',   value: formatOffset(c.end_offset) },
    { label: 'Size',         value: formatBytes(c.size_bytes) },
    { label: 'Status',       value: <StatusLabel status={c.status} /> },
    { label: 'Note',         value: c.note || '—' },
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

      <div style={{
        border:       '1px solid var(--color-line)',
        borderRadius: '3px',
        padding:      '12px 16px',
        background:   'var(--color-surface)',
        overflowX:    'auto',
      }}>
        <HexViewer
          imageId={imageId}
          offset={c.start_offset}
          length={256}
          headerLength={c.header_length}
        />
      </div>
    </div>
  )
}
