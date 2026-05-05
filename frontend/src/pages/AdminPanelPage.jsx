import { useEffect, useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'

import RegistrySeal from '../components/RegistrySeal'
import TrustFooter from '../components/TrustFooter'
import { api, getErrorMessage } from '../lib/api'
import { useAuthStore } from '../store/authStore'

export default function AdminPanelPage() {
  const navigate = useNavigate()
  const { isAdminAuthenticated, admin_token, adminLogout } = useAuthStore()

  const [health, setHealth] = useState(null)
  const [audit, setAudit] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    let mounted = true
    const load = async () => {
      try {
        const [healthRes, auditRes] = await Promise.all([api.health(), api.resolveAudit()])
        if (!mounted) return
        setHealth(healthRes.data)
        setAudit(auditRes.data ?? [])
      } catch (loadError) {
        if (mounted) {
          setError(getErrorMessage(loadError))
        }
      }
    }
    load()
    return () => {
      mounted = false
    }
  }, [])

  if (!isAdminAuthenticated) {
    return <Navigate to="/admin-login" replace />
  }

  const statusText = error ? 'Registry Signal Degraded' : health ? 'Authority View Ready' : 'Awaiting Health Snapshot'
  const statusClass = error ? 'status-error' : health ? 'status-ready' : 'status-warn'

  return (
    <main className="surface dashboard-surface">
      <header className="panel dashboard-header">
        <div>
          <RegistrySeal variant="lockup" size={24} />
          <h1>Admin Panel</h1>
          <p className="helper-text">Authority token loaded in memory only.</p>
          <p className={`status-indicator ${statusClass}`}>{statusText}</p>
        </div>
        <div className="header-actions">
          <button type="button" onClick={() => navigate('/dashboard')}>Operator Dashboard</button>
          <button type="button" onClick={() => { adminLogout(); navigate('/admin-login') }}>Logout</button>
        </div>
      </header>

      {error ? <p className="helper-text error-text">{error}</p> : null}

      <section className="grid-two">
        <section className="panel">
          <h3>System Health</h3>
          {health ? (
            <dl className="health-grid">
              <div><dt>Status</dt><dd>{health.status}</dd></div>
              <div><dt>Version</dt><dd>{health.version}</dd></div>
              <div><dt>Total Objects</dt><dd>{health.total_objects}</dd></div>
              <div><dt>Total Batches</dt><dd>{health.total_batches}</dd></div>
              <div><dt>Total Disputes</dt><dd>{health.total_disputes}</dd></div>
            </dl>
          ) : (
            <p className="helper-text">Loading...</p>
          )}
          <p className="helper-text mono">Token: {admin_token?.slice(0, 12) || 'none'}...</p>
        </section>

        <section className="panel">
          <h3>Dispute Audit (Append-only)</h3>
          {audit.length === 0 ? (
            <p className="helper-text">No disputes logged yet.</p>
          ) : (
            <ul className="list scroll-list">
              {audit.map((item) => (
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
      <TrustFooter />
    </main>
  )
}
