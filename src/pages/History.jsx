import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { buildReportUrl, deleteImage, deleteScan, listImages, listScans } from '../api.js'
import { formatBytes } from '../lib/format.js'
import HashText from '../components/HashText.jsx'

function formatDate(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  const pad = n => String(n).padStart(2, '0')
  return `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())} ${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}`
}

function StatCard({ label, value }) {
  return (
    <div style={{
      background: 'var(--color-surface)',
      border: '1px solid var(--color-line)',
      borderRadius: '6px',
      padding: '14px 16px',
    }}>
      <div style={{ fontSize: '11px', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-muted)' }}>
        {label}
      </div>
      <div style={{ fontSize: '20px', fontWeight: 600, color: 'var(--color-ink)', marginTop: '2px' }}>
        {value}
      </div>
    </div>
  )
}

function IntegrityBadge({ value }) {
  const color = value === 'match'
    ? 'var(--color-valid)'
    : value === 'mismatch'
      ? 'var(--color-corrupt)'
      : 'var(--color-muted)'
  return (
    <span style={{ fontSize: '12px', fontWeight: value === 'mismatch' ? 700 : 500, color }}>
      {value === 'match' ? 'match' : value === 'mismatch' ? 'MISMATCH' : 'pending'}
    </span>
  )
}

export default function History() {
  const [tab, setTab] = useState('scans')
  const [scans, setScans] = useState([])
  const [images, setImages] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [confirmKey, setConfirmKey] = useState(null)
  const [busyKey, setBusyKey] = useState(null)

  useEffect(() => {
    let active = true
    Promise.all([listScans(), listImages()])
      .then(([s, i]) => {
        if (!active) return
        setScans(s)
        setImages(i)
        setError(null)
        setLoading(false)
      })
      .catch(err => {
        if (!active) return
        setError(err)
        setLoading(false)
      })
    return () => { active = false }
  }, [])

  async function handleDeleteScan(id) {
    setBusyKey(`scan-${id}`)
    setError(null)
    try {
      await deleteScan(id)
      setScans(prev => prev.filter(s => s.id !== id))
      setImages(await listImages())
      setConfirmKey(null)
    } catch (err) {
      setError(err)
    } finally {
      setBusyKey(null)
    }
  }

  async function handleDeleteImage(id) {
    setBusyKey(`image-${id}`)
    setError(null)
    try {
      await deleteImage(id)
      setImages(prev => prev.filter(i => i.id !== id))
      setScans(prev => prev.filter(s => s.image_id !== id))
      setConfirmKey(null)
    } catch (err) {
      setError(err)
    } finally {
      setBusyKey(null)
    }
  }

  const totalBytesScanned = scans.reduce((sum, s) => sum + (s.bytes_scanned ?? 0), 0)
  const totalRecovered = images.reduce((sum, i) => sum + (i.recovered_count || 0), 0)

  return (
    <div style={{ paddingTop: '32px', paddingBottom: '56px' }}>
      <div style={{
        display: 'flex',
        alignItems: 'flex-end',
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        gap: '16px',
        marginBottom: '20px',
      }}>
        <div>
          <h1 className="page-title">My scans</h1>
          <p style={{ margin: '4px 0 0', fontSize: '13px', color: 'var(--color-muted)' }}>
            Only your uploaded images, scan runs, and recovered files are visible here.
          </p>
        </div>

        <Link to="/scan" className="btn-primary" style={{ textDecoration: 'none' }}>
          New scan
        </Link>
      </div>

      {/* Stats */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))',
        gap: '12px',
        marginBottom: '24px',
      }}>
        <StatCard label="Images" value={images.length} />
        <StatCard label="Scans" value={scans.length} />
        <StatCard label="Recovered files" value={totalRecovered} />
        <StatCard label="Bytes scanned" value={formatBytes(totalBytesScanned)} />
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '6px', marginBottom: '14px' }}>
        <button
          type="button"
          className={`btn-ghost${tab === 'scans' ? ' active' : ''}`}
          onClick={() => { setTab('scans'); setConfirmKey(null) }}
        >
          Scans ({scans.length})
        </button>
        <button
          type="button"
          className={`btn-ghost${tab === 'images' ? ' active' : ''}`}
          onClick={() => { setTab('images'); setConfirmKey(null) }}
        >
          Images ({images.length})
        </button>
      </div>

      {error && (
        <p style={{ margin: '0 0 12px', fontSize: '13px', color: 'var(--color-corrupt)' }}>
          {String(error?.detail ?? error)}
        </p>
      )}

      {loading ? (
        <p style={{ fontSize: '13px', color: 'var(--color-muted)' }}>Loading your workspace…</p>
      ) : tab === 'scans' ? (
        scans.length === 0 ? (
          <div style={emptyBox}>
            No scans yet. <Link to="/scan" style={{ color: 'var(--color-ink)' }}>Upload a disk image</Link> to start your first scan.
          </div>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Scan</th>
                  <th>Image</th>
                  <th>Status</th>
                  <th>Findings</th>
                  <th>Recovered</th>
                  <th>Integrity</th>
                  <th>Started (UTC)</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {scans.map(s => {
                  const key = `scan-${s.id}`
                  const isConfirm = confirmKey === key
                  const c = s.counts || {}
                  return (
                    <tr key={s.id}>
                      <td className="mono">#{s.id}</td>
                      <td>{s.image_filename}</td>
                      <td style={{ color: s.status === 'failed' ? 'var(--color-corrupt)' : s.status === 'finished' ? 'var(--color-valid)' : 'var(--color-muted)' }}>
                        {s.status}
                      </td>
                      <td style={{ fontSize: '12px', color: 'var(--color-muted)', whiteSpace: 'nowrap' }}>
                        <span style={{ color: 'var(--color-valid)' }}>{c.valid ?? 0} ok</span>
                        {' · '}{c.corrupt ?? 0} bad
                        {' · '}{c.truncated ?? 0} trunc
                        {' · '}{s.rejected_total ?? c.rejected ?? 0} rej
                      </td>
                      <td className="mono">{s.recovered_count}</td>
                      <td><IntegrityBadge value={s.integrity} /></td>
                      <td className="mono" style={{ fontSize: '12px', color: 'var(--color-muted)', whiteSpace: 'nowrap' }}>
                        {formatDate(s.started_at)}
                      </td>
                      <td>
                        <div style={{ display: 'flex', gap: '6px', alignItems: 'center', flexWrap: 'nowrap' }}>
                          <Link to={`/scans/${s.id}`} className="btn-ghost" style={{ fontSize: '12px', padding: '2px 8px', textDecoration: 'none' }}>
                            Open
                          </Link>
                          {s.status === 'finished' && (
                            <>
                              <a href={buildReportUrl(s.id, 'html')} download className="btn-ghost" style={{ fontSize: '12px', padding: '2px 8px', textDecoration: 'none' }}>
                                HTML
                              </a>
                              <a href={buildReportUrl(s.id, 'json')} download className="btn-ghost" style={{ fontSize: '12px', padding: '2px 8px', textDecoration: 'none' }}>
                                JSON
                              </a>
                            </>
                          )}
                          {s.status !== 'running' && (
                            isConfirm ? (
                              <>
                                <button
                                  type="button"
                                  className="btn-ghost"
                                  disabled={busyKey === key}
                                  onClick={() => handleDeleteScan(s.id)}
                                  style={{ fontSize: '12px', padding: '2px 8px', color: 'var(--color-corrupt)', borderColor: 'var(--color-corrupt)' }}
                                >
                                  {busyKey === key ? 'Deleting…' : 'Confirm'}
                                </button>
                                <button
                                  type="button"
                                  className="btn-plain"
                                  onClick={() => setConfirmKey(null)}
                                >
                                  Cancel
                                </button>
                              </>
                            ) : (
                              <button
                                type="button"
                                className="btn-plain"
                                onClick={() => setConfirmKey(key)}
                                style={{ color: 'var(--color-corrupt)' }}
                              >
                                Delete
                              </button>
                            )
                          )}
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )
      ) : images.length === 0 ? (
        <div style={emptyBox}>
          No uploaded images yet. <Link to="/scan" style={{ color: 'var(--color-ink)' }}>Upload one</Link> to get started.
        </div>
      ) : (
        <div style={{ overflowX: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Image</th>
                <th>Size</th>
                <th>SHA-256</th>
                <th>Scans</th>
                <th>Recovered</th>
                <th>Uploaded (UTC)</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {images.map(img => {
                const key = `image-${img.id}`
                const isConfirm = confirmKey === key
                return (
                  <tr key={img.id}>
                    <td>{img.filename}</td>
                    <td style={{ whiteSpace: 'nowrap' }}>{formatBytes(img.size_bytes)}</td>
                    <td><HashText hash={img.sha256_before} /></td>
                    <td className="mono">{img.scan_count}</td>
                    <td className="mono">{img.recovered_count}</td>
                    <td className="mono" style={{ fontSize: '12px', color: 'var(--color-muted)', whiteSpace: 'nowrap' }}>
                      {formatDate(img.uploaded_at)}
                    </td>
                    <td>
                      {isConfirm ? (
                        <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
                          <button
                            type="button"
                            className="btn-ghost"
                            disabled={busyKey === key}
                            onClick={() => handleDeleteImage(img.id)}
                            style={{ fontSize: '12px', padding: '2px 8px', color: 'var(--color-corrupt)', borderColor: 'var(--color-corrupt)' }}
                          >
                            {busyKey === key ? 'Deleting…' : 'Confirm delete'}
                          </button>
                          <button
                            type="button"
                            className="btn-plain"
                            onClick={() => setConfirmKey(null)}
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <button
                          type="button"
                          className="btn-plain"
                          onClick={() => setConfirmKey(key)}
                          style={{ color: 'var(--color-corrupt)' }}
                        >
                          Delete
                        </button>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

const emptyBox = {
  padding: '28px 20px',
  border: '1px dashed var(--color-line)',
  borderRadius: '6px',
  background: 'var(--color-surface)',
  fontSize: '13px',
  color: 'var(--color-muted)',
}
