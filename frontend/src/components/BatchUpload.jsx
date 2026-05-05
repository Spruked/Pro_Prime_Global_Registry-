import { useRef, useState } from 'react'

import { api, getErrorMessage } from '../lib/api'

async function sha256Hex(value) {
  const bytes = new TextEncoder().encode(value)
  const digest = await crypto.subtle.digest('SHA-256', bytes)
  return Array.from(new Uint8Array(digest)).map((b) => b.toString(16).padStart(2, '0')).join('')
}

function formatBytes(bytes) {
  if (!bytes && bytes !== 0) return 'unknown size'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export default function BatchUpload({ sessionToken, onUploaded, onError }) {
  const fileInputRef = useRef(null)
  const [dragActive, setDragActive] = useState(false)
  const [fileMeta, setFileMeta] = useState('')
  const [progress, setProgress] = useState(0)
  const [status, setStatus] = useState('')
  const [busy, setBusy] = useState(false)

  const processFile = async (file) => {
    if (!file) return
    setFileMeta(`${file.name} (${formatBytes(file.size)})`)
    setBusy(true)
    setStatus('Uploading...')
    setProgress(8)

    try {
      const encryptedPayload = await file.text()
      const batchManifestHash = await sha256Hex(encryptedPayload)

      const response = await api.uploadBatch(
        sessionToken,
        encryptedPayload,
        batchManifestHash,
        (event) => {
          if (!event.total) return
          const ratio = Math.round((event.loaded / event.total) * 100)
          setProgress(Math.max(12, ratio))
        }
      )

      setProgress(100)
      setStatus(`Upload complete: ${response.data.status}`)
      onUploaded(response.data)
    } catch (error) {
      const message = getErrorMessage(error)
      setStatus(`Upload failed: ${message}`)
      onError(message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="panel">
      <h3>Batch Upload</h3>
      <p className="helper-text">Use file picker on mobile. Drag/drop remains available on desktop.</p>

      <input
        type="file"
        accept=".json,.bin"
        onChange={(event) => processFile(event.target.files?.[0])}
        style={{ display: 'none' }}
        ref={fileInputRef}
      />
      <button type="button" onClick={() => fileInputRef.current?.click()} className="full-button">
        Select Batch File
      </button>

      <div
        className="drop-zone desktop-only"
        onDragOver={(event) => {
          event.preventDefault()
          setDragActive(true)
        }}
        onDragLeave={() => setDragActive(false)}
        onDrop={(event) => {
          event.preventDefault()
          setDragActive(false)
          processFile(event.dataTransfer.files?.[0])
        }}
        aria-hidden
      >
        <p className={dragActive ? 'helper-text' : ''}>Drop encrypted batch file here</p>
      </div>

      <p className="helper-text">{fileMeta || 'No file selected yet.'}</p>

      <div className="progress-wrap">
        <div className="progress-bar" style={{ width: `${progress}%` }} />
      </div>
      <p className="helper-text">{busy ? 'Processing...' : status || 'No upload yet.'}</p>
    </section>
  )
}
