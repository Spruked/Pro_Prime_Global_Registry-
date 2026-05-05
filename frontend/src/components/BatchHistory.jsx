import { useEffect, useMemo, useState } from 'react'

import { api, getErrorMessage } from '../lib/api'
import StatusBadge from './StatusBadge'

export default function BatchHistory({ operatorId, refreshKey = 0, onError }) {
  const [batches, setBatches] = useState([])
  const [expanded, setExpanded] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    if (!operatorId) return
    let mounted = true
    const load = async () => {
      setLoading(true)
      try {
        const response = await api.resolveOperator(operatorId)
        if (mounted) {
          setBatches(response.data?.batches ?? [])
        }
      } catch (error) {
        if (mounted) {
          onError(getErrorMessage(error))
        }
      } finally {
        if (mounted) {
          setLoading(false)
        }
      }
    }
    load()
    return () => {
      mounted = false
    }
  }, [operatorId, refreshKey, onError])

  const sortedBatches = useMemo(
    () => [...batches].sort((a, b) => new Date(b.submitted_at) - new Date(a.submitted_at)),
    [batches]
  )

  if (loading) {
    return <section className="panel">Loading batch history...</section>
  }

  return (
    <section className="panel">
      <h3>My Batches</h3>
      {sortedBatches.length === 0 ? (
        <p className="helper-text">No batches recorded for this operator yet.</p>
      ) : (
        <div className="card-list scroll-list">
          {sortedBatches.map((batch) => {
            const isOpen = expanded === batch.batch_id
            return (
              <article key={batch.batch_id} className="batch-card">
                <button
                  type="button"
                  className="batch-card-header"
                  onClick={() => setExpanded((current) => current === batch.batch_id ? '' : batch.batch_id)}
                >
                  <StatusBadge state={batch.status} />
                  <span className="batch-date">{new Date(batch.submitted_at).toLocaleString()}</span>
                </button>
                <div className="batch-id mono">{batch.batch_id}</div>
                <div className="batch-objects">{(batch.object_ids ?? []).length} objects</div>
                {isOpen ? (
                  <div className="nested-list">
                    {(batch.object_ids ?? []).length === 0 ? (
                      <p className="helper-text">No object IDs in this batch record.</p>
                    ) : (
                      <ul>
                        {(batch.object_ids ?? []).map((objectId) => (
                          <li key={objectId} className="mono">{objectId}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                ) : null}
              </article>
            )
          })}
        </div>
      )}
    </section>
  )
}
