import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import RegistrySeal from '../components/RegistrySeal'
import TrustFooter from '../components/TrustFooter'
import { api, getErrorMessage } from '../lib/api'
import { useAuthStore } from '../store/authStore'

export default function LoginPage() {
  const navigate = useNavigate()
  const login = useAuthStore((state) => state.login)

  const [operatorId, setOperatorId] = useState('')
  const [licenseId, setLicenseId] = useState('')
  const [signature, setSignature] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const onSubmit = async (event) => {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const response = await api.createSession(operatorId.trim(), licenseId.trim(), signature.trim())
      login(
        {
          operator_id: response.data.operator_id,
          license_id: response.data.license_id,
          epoch_id: response.data.epoch_id
        },
        response.data.session_token
      )
      navigate('/dashboard')
    } catch (submitError) {
      setError(getErrorMessage(submitError))
    } finally {
      setBusy(false)
    }
  }

  const statusText = busy
    ? 'Validating Signature'
    : error
      ? 'Invalid Signature or Credentials'
      : 'Awaiting Input'
  const statusClass = busy ? 'status-warn' : error ? 'status-error' : 'status-warn'

  return (
    <main className="surface auth-surface">
      <section className="panel login-panel container">
        <RegistrySeal variant="lockup" size={26} />
        <div className="title-block">
          <h1>Authorized Operator Access</h1>
          <p className="helper-text">
            Operators sign registry-issued credentials to initiate secure sessions.
          </p>
          <p className="helper-text">
            All access is cryptographically verified and time-bound.
          </p>
        </div>
        <p className={`status-indicator ${statusClass}`}>{statusText}</p>
        <details className="panel-tip">
          <summary>How to sign on mobile/desktop</summary>
          <p className="helper-text">
            Sign message format: <span className="mono">operator_id:license_id:epoch_id</span>.
            Epoch ID is derived by the registry from issued time + 7 day duration.
          </p>
        </details>
        <form onSubmit={onSubmit} className="stack-form">
          <label>
            <span className="field-label">Operator ID</span>
            <input value={operatorId} onChange={(event) => setOperatorId(event.target.value)} required className="mobile-full" />
          </label>
          <label>
            <span className="field-label">License ID</span>
            <input value={licenseId} onChange={(event) => setLicenseId(event.target.value)} required className="mobile-full" />
          </label>
          <label>
            <span className="field-label">Signature (Base64 Ed25519)</span>
            <textarea
              rows={5}
              value={signature}
              onChange={(event) => setSignature(event.target.value)}
              className="mono mobile-full"
              required
            />
          </label>
          <button type="submit" disabled={busy} className="full-button">{busy ? 'Signing in...' : 'Create Session'}</button>
        </form>
        {error ? <p className="helper-text error-text">{error}</p> : null}
        <p className="helper-text"><Link to="/verify">Back to public verify</Link></p>
      </section>
      <TrustFooter />
    </main>
  )
}
