import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import RegistrySeal from '../components/RegistrySeal'
import TrustFooter from '../components/TrustFooter'
import { api, getErrorMessage } from '../lib/api'
import { useAuthStore } from '../store/authStore'

export default function AdminLoginPage() {
  const navigate = useNavigate()
  const adminLogin = useAuthStore((state) => state.adminLogin)

  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const onSubmit = async (event) => {
    event.preventDefault()
    if (!username.trim() || !password.trim()) {
      setError('Enter admin username and password.')
      return
    }
    setBusy(true)
    setError('')
    try {
      const response = await api.adminLogin(username.trim(), password)
      adminLogin(response.data.admin_token)
      navigate('/admin')
    } catch (loginError) {
      setError(getErrorMessage(loginError))
    } finally {
      setBusy(false)
    }
  }

  const statusText = busy
    ? 'Validating Authority Credentials'
    : error
      ? 'Invalid Authority Credentials'
      : 'Awaiting Input'
  const statusClass = busy ? 'status-warn' : error ? 'status-error' : 'status-warn'

  return (
    <main className="surface auth-surface">
      <section className="panel login-panel">
        <RegistrySeal variant="lockup" size={26} />
        <div className="title-block">
          <h1>Registry Authority Access</h1>
          <p className="helper-text">
            Administrative access controls issuance, validation, and dispute resolution
            within the Pro Prime Global Registry.
          </p>
          <p className="helper-text">
            All actions are logged, hashed, and permanently auditable.
          </p>
        </div>
        <p className={`status-indicator ${statusClass}`}>{statusText}</p>
        <form className="stack-form" onSubmit={onSubmit}>
          <label>
            <span className="field-label">Admin Username</span>
            <input value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="username" />
          </label>
          <label>
            <span className="field-label">Admin Password</span>
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete="current-password"
            />
          </label>
          <button type="submit" className="full-button" disabled={busy}>
            {busy ? 'Signing In...' : 'Enter Admin Panel'}
          </button>
        </form>
        {error ? <p className="helper-text error-text">{error}</p> : null}
        <p className="helper-text"><Link to="/verify">Back to verify</Link></p>
      </section>
      <TrustFooter />
    </main>
  )
}
