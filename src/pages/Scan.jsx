import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { getFileTypes, startScan } from '../api.js'
import UploadPanel   from '../components/UploadPanel.jsx'
import ImageInfo     from '../components/ImageInfo.jsx'
import ScanSettings  from '../components/ScanSettings.jsx'
import HexViewer     from '../components/HexViewer.jsx'

function Section({ children }) {
  return (
    <div style={{ marginTop: '40px' }}>
      {children}
    </div>
  )
}

export default function Scan() {
  const navigate = useNavigate()

  const [image, setImage] = useState(null)

  const [fileTypes,     setFileTypes]     = useState([])
  const [ftLoading,     setFtLoading]     = useState(true)
  const [ftError,       setFtError]       = useState(null)

  const [selectedTypes,   setSelectedTypes]   = useState(new Set())
  const [sectorAligned,   setSectorAligned]   = useState(true)
  const [maxFileSizeMb,   setMaxFileSizeMb]   = useState(10)

  const [starting,  setStarting]  = useState(false)
  const [startError, setStartError] = useState(null)

  useEffect(() => {
    let cancelled = false
    setFtLoading(true)
    setFtError(null)

    getFileTypes()
      .then(types => {
        if (cancelled) return
        setFileTypes(types)
        setSelectedTypes(new Set(types.map(t => t.id)))
        setFtLoading(false)
      })
      .catch(err => {
        if (cancelled) return
        setFtError(err)
        setFtLoading(false)
      })

    return () => { cancelled = true }
  }, [])

  function handleSettingsChange(key, value) {
    if (key === 'selectedTypes') setSelectedTypes(value)
    if (key === 'sectorAligned')  setSectorAligned(value)
    if (key === 'maxFileSizeMb')  setMaxFileSizeMb(value)
  }

  async function handleStartScan() {
    if (!image) return
    setStarting(true)
    setStartError(null)
    try {
      const result = await startScan(image.id, {
        types:          [...selectedTypes],
        sector_aligned: sectorAligned,
        max_file_size:  maxFileSizeMb * 1024 * 1024,
      })
      navigate(`/scans/${result.scan_id}`)
    } catch (err) {
      setStartError(err)
      setStarting(false)
    }
  }

  return (
    <div style={{ paddingTop: '32px', paddingBottom: '48px' }}>

      <p className="section-heading">Upload image</p>
      <UploadPanel onUpload={setImage} />

      {image && (
        <Section>
          <p className="section-heading">Image details</p>
          <ImageInfo image={image} />

          <div style={{ marginTop: '24px' }}>
            <p className="section-heading">Hex preview — first 256 bytes</p>
            <div style={{
              border:     '1px solid var(--color-line)',
              borderRadius: '3px',
              padding:    '12px 16px',
              background: 'var(--color-surface)',
              overflowX:  'auto',
            }}>
              <HexViewer
                imageId={image.id}
                offset={0}
                length={256}
                headerLength={0}
              />
            </div>
          </div>
        </Section>
      )}

      <Section>
        <p className="section-heading">Scan settings</p>

        {ftLoading ? (
          <p style={{ fontSize: '13px', color: 'var(--color-muted)' }}>
            Loading file types…
          </p>
        ) : ftError ? (
          <p style={{ fontSize: '13px', color: 'var(--color-corrupt)' }}>
            Failed to load file types: {String(ftError.detail ?? ftError)} ({ftError.status ?? '—'})
          </p>
        ) : (
          <ScanSettings
            fileTypes={fileTypes}
            values={{ selectedTypes, sectorAligned, maxFileSizeMb }}
            onChange={handleSettingsChange}
            onStart={handleStartScan}
            disabled={!image || starting}
          />
        )}

        {startError && (
          <p style={{ marginTop: '10px', fontSize: '13px', color: 'var(--color-corrupt)' }}>
            Scan failed: {String(startError.detail ?? startError)} ({startError.status ?? '—'})
          </p>
        )}

        {!image && !ftLoading && !ftError && (
          <p style={{ marginTop: '12px', fontSize: '12px', color: 'var(--color-muted)' }}>
            No image uploaded yet.
          </p>
        )}
      </Section>

    </div>
  )
}
