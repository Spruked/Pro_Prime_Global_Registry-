import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'

import BatchHistory from '../components/BatchHistory'
import BatchUpload from '../components/BatchUpload'
import ObjectSearch from '../components/ObjectSearch'
import RegistrySeal from '../components/RegistrySeal'
import TrustFooter from '../components/TrustFooter'
import { api, getErrorMessage } from '../lib/api'
import { useAuthStore } from '../store/authStore'

const tabs = [
  { key: 'upload', label: 'Upload', icon: '↑' },
  { key: 'objects', label: 'My Objects', icon: '□' },
  { key: 'health', label: 'Health', icon: '+' }
]

export default function DashboardPage() {
  const navigate = useNavigate()
  const { operator, session_token, isAuthenticated, logout } = useAuthStore()

  const [tab, setTab] = useState('upload')
  const [refreshKey, setRefreshKey] = useState(0)
  const [lastUpload, setLastUpload] = useState(null)
  const [health, setHealth] = useState(null)
  const [auditPreview, setAuditPreview] = useState([])
  const [error, setError] = useState('')

  const handleError = useCallback((message) => {
    setError(message)
    if (message === 'token_revoked' || message === 'invalid_token') {
      logout()
      navigate('/login')
    }
  }, [logout, navigate])

  useEffect(() => {
    if (tab !== 'health') return
    let mounted = true
    const load = async () => {
      try {
        const [healthRes, auditRes] = await Promise.all([api.health(), api.resolveAudit()])
        if (!mounted) return
        setHealth(healthRes.data)
        setAuditPreview((auditRes.data ?? []).slice(-10).reverse())
      } catch (loadError) {
        if (mounted) {
          handleError(getErrorMessage(loadError))
        }
      }
    }
    load()
    return () => {
      mounted = false
    }
  }, [tab, handleError])

  const operatorLicense = useMemo(() => operator?.license_id ?? '', [operator])

  if (!isAuthenticated || !session_token) {
    return <Navigate to="/login" replace />
  }

  return (
    <main className="surface dashboard-surface">
      <header className="panel dashboard-header container">
        <div>
          <h1>Operator Dashboard</h1>
          <p className="helper-text">Operator: <span className="mono">{operator?.operator_id}</span></p>
        </div>
        <div className="header-actions">
          <RegistrySeal size={24} />
          <Link className="button-link" to="/admin-login">Admin Login</Link>
          <button type="button" onClick={() => { logout(); navigate('/login') }}>Logout</button>
        </div>
      </header>

      <nav className="tab-nav mobile-stack">
        {tabs.map((entry) => (
          <button
            key={entry.key}
            type="button"
            onClick={() => setTab(entry.key)}
            className={tab === entry.key ? 'active' : ''}
          >
            <span className="mobile-only">{entry.icon}</span>
            <span className="desktop-only">{entry.label}</span>
          </button>
        ))}
      </nav>

      {error ? <p className="helper-text error-text">{error}</p> : null}

      {tab === 'upload' ? (
        <section className="grid-two mobile-stack tab-panel">
          <BatchUpload
            sessionToken={session_token}
            onUploaded={(data) => {
              setLastUpload(data)
              setRefreshKey((value) => value + 1)
            }}
            onError={handleError}
          />
          <section className="panel">
            <h3>Upload Result</h3>
            {lastUpload ? (
              <>
                <p>Status: <strong>{lastUpload.status}</strong></p>
                <p className="mono">Batch ID: {lastUpload.batch_id}</p>
                <p className="helper-text">Check batch report for discrepancy details.</p>
              </>
            ) : (
              <p className="helper-text">No upload yet.</p>
            )}
          </section>
        </section>
      ) : null}

      {tab === 'objects' ? (
        <section className="grid-two mobile-stack tab-panel">
          <BatchHistory operatorId={operator?.operator_id} refreshKey={refreshKey} onError={handleError} />
          <ObjectSearch operatorLicense={operatorLicense} onError={handleError} />
        </section>
      ) : null}

      {tab === 'health' ? (
        <section className="grid-two mobile-stack tab-panel">
          <section className="panel">
            <h3>Registry Health</h3>
            {health ? (
              <dl className="health-grid">
                <div><dt>Status</dt><dd>{health.status}</dd></div>
                <div><dt>Version</dt><dd>{health.version}</dd></div>
                <div><dt>Total Objects</dt><dd>{health.total_objects}</dd></div>
                <div><dt>Total Batches</dt><dd>{health.total_batches}</dd></div>
                <div><dt>Total Disputes</dt><dd>{health.total_disputes}</dd></div>
                <div><dt>Phases</dt><dd>{(health.phases_complete ?? []).join(', ')}</dd></div>
              </dl>
            ) : (
              <p className="helper-text">Loading health metrics...</p>
            )}
          </section>
          <section className="panel">
            <h3>Audit Log Preview</h3>
            {auditPreview.length === 0 ? (
              <p className="helper-text">No disputes logged yet.</p>
            ) : (
              <ul className="list scroll-list">
                {auditPreview.map((item) => (
                  <li key={item.dispute_id} className="list-item">
                    <p className="mono">{item.dispute_id}</p>
                    <p className="helper-text">{item.resolution_type} | {item.decision_basis}</p>
                    <p className="mono hash">{item.audit_hash}</p>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </section>
      ) : null}
      <TrustFooter />
    </main>
  )
}
