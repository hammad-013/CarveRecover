import { useState, useRef } from 'react'
import { uploadImage } from '../api.js'

export default function UploadPanel({ onUpload }) {
  const [dragging, setDragging] = useState(false)
  const [loading,  setLoading]  = useState(false)
  const [error,    setError]    = useState(null)
  const inputRef = useRef(null)

  async function handleFile(file) {
    if (!file) return
    setError(null)
    setLoading(true)
    try {
      const image = await uploadImage(file)
      onUpload(image)
    } catch (err) {
      setError(err)
    } finally {
      setLoading(false)
    }
  }

  function onDragOver(e) {
    e.preventDefault()    
    setDragging(true)
  }
  function onDragLeave(e) {
    if (!e.currentTarget.contains(e.relatedTarget)) setDragging(false)
  }
  function onDrop(e) {
    e.preventDefault()
    setDragging(false)
    const file = e.dataTransfer.files[0]
    if (file) handleFile(file)
  }

  function onInputChange(e) {
    handleFile(e.target.files[0])
    e.target.value = ''
  }

  return (
    <div>
      <div
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        onDrop={onDrop}
        onClick={() => !loading && inputRef.current?.click()}
        style={{
          border:        `1px dashed ${dragging ? 'var(--color-ink)' : 'var(--color-line)'}`,
          borderRadius:  '3px',
          padding:       '32px 24px',
          backgroundColor: dragging ? 'var(--color-hover)' : 'var(--color-surface)',
          cursor:        loading ? 'default' : 'pointer',
          transition:    'border-color 100ms, background-color 100ms',
        }}
      >
        {loading ? (
          <p style={{ margin: 0, fontSize: '13px', color: 'var(--color-muted)' }}>
            Uploading…
          </p>
        ) : (
          <>
            <p style={{ margin: '0 0 4px', fontSize: '14px', color: 'var(--color-ink)' }}>
              Drop a disk image here, or click to browse.
            </p>
            <p style={{ margin: 0, fontSize: '12px', color: 'var(--color-muted)' }}>
              Accepts any file. Maximum 100 MB.
            </p>
          </>
        )}
      </div>

      <input
        ref={inputRef}
        type="file"
        onChange={onInputChange}
        style={{ display: 'none' }}
        aria-label="Upload disk image"
      />

      {error && (
        <p style={{ margin: '8px 0 0', fontSize: '13px', color: 'var(--color-corrupt)' }}>
          Upload failed: {String(error.detail ?? error)} ({error.status ?? '—'})
        </p>
      )}
    </div>
  )
}
