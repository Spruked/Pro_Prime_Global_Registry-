import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'

import RegistrySeal from '../components/RegistrySeal'
import TrustFooter from '../components/TrustFooter'
import VerifyCard from '../components/VerifyCard'
import { api, getErrorMessage } from '../lib/api'

export default function VerifyPage() {
  const [objectId, setObjectId] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [scannerActive, setScannerActive] = useState(false)
  const [scannerError, setScannerError] = useState('')
  const cameraSupported = Boolean(navigator.mediaDevices?.getUserMedia)
  const scannerRef = useRef(null)
  const videoRef = useRef(null)

  const runLookup = async (value) => {
    setLoading(true)
    setError('')
    try {
      const response = await api.resolveObject(value)
      setResult(response.data)
    } catch (lookupError) {
      setResult(null)
      setError(getErrorMessage(lookupError))
    } finally {
      setLoading(false)
    }
  }

  const stopScanner = () => {
    if (scannerRef.current) {
      scannerRef.current.reset()
      scannerRef.current = null
    }
    setScannerActive(false)
  }

  const startScanner = async () => {
    if (!cameraSupported) {
      setScannerError('Camera not supported on this device. Use manual object ID input.')
      return
    }

    setScannerError('')
    setScannerActive(true)

    try {
      const { BrowserMultiFormatReader } = await import('@zxing/library')
      const reader = new BrowserMultiFormatReader()
      scannerRef.current = reader
      await reader.decodeFromVideoDevice(null, videoRef.current, (resultValue) => {
        if (resultValue) {
          const scanned = resultValue.getText()
          setObjectId(scanned)
          stopScanner()
          runLookup(scanned)
        }
      })
    } catch {
      setScannerError('Unable to open camera. You can still verify manually.')
      stopScanner()
    }
  }

  useEffect(() => () => stopScanner(), [])

  const statusText = loading
    ? 'Awaiting Registry Response'
    : error
      ? 'Invalid Verification Request'
      : result
        ? 'Verification Record Loaded'
        : 'Awaiting Input'

  const statusClass = loading
    ? 'status-warn'
    : error
      ? 'status-error'
      : result
        ? 'status-ready'
        : 'status-warn'

  return (
    <main className="surface verify-surface">
      <div className="top-links">
        <RegistrySeal size={34} />
        <div className="top-links-right">
          <Link className="subtle-link" to="/login">Operator Login</Link>
          <Link className="subtle-link" to="/admin-login">Admin Login</Link>
        </div>
      </div>
      <section className="hero panel container">
        <div className="title-block">
        <h1>Global Object Verification</h1>
          <p>
            Verify the authenticity, ownership, and integrity of registered digital objects.
          </p>
          <p className="helper-text">
            Each record is cryptographically sealed, time-bound, and independently verifiable.
          </p>
        </div>
        <p className={`status-indicator ${statusClass}`}>{statusText}</p>
        <form
          className="verify-form mobile-stack"
          onSubmit={(event) => {
            event.preventDefault()
            if (!objectId.trim()) {
              setError('Please enter an object ID.')
              return
            }
            runLookup(objectId.trim())
          }}
        >
          <input
            value={objectId}
            onChange={(event) => setObjectId(event.target.value)}
            placeholder="Object ID"
            className="mono mobile-full"
          />
          <button type="submit" disabled={loading} className="mobile-full">Verify</button>
          <button
            type="button"
            onClick={scannerActive ? stopScanner : startScanner}
            disabled={!cameraSupported}
            className="mobile-full"
          >
            {scannerActive ? 'Stop QR' : 'Scan QR'}
          </button>
        </form>
        {!cameraSupported ? <p className="helper-text">Camera unavailable — manual input mode.</p> : null}
        {scannerError ? <p className="helper-text error-text">{scannerError}</p> : null}
        {scannerActive ? <video ref={videoRef} className="scanner" /> : null}
      </section>
      <VerifyCard data={result} loading={loading} error={error} />
      <TrustFooter />
    </main>
  )
}
