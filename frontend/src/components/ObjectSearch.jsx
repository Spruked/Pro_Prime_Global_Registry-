import { useState } from 'react'

import { api, getErrorMessage } from '../lib/api'
import StatusBadge from './StatusBadge'

export default function ObjectSearch({ operatorLicense, onError }) {
  const [objectId, setObjectId] = useState('')
  const [results, setResults] = useState([])
  const [expanded, setExpanded] = useState('')
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState('')

  const onSearch = async (event) => {
    event.preventDefault()
    if (!objectId.trim()) {
      setMessage('Enter an object ID to search.')
      return
    }

    setLoading(true)
    setMessage('')
    try {
      const response = await api.resolveObject(objectId.trim())
      const row = response.data
      setResults((prev) => [row, ...prev.filter((item) => item.object_id !== row.object_id)].slice(0, 10))
      setExpanded(row.object_id)
    } catch (error) {
      const text = getErrorMessage(error)
      setMessage(text)
      onError(text)
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="panel">
      <h3>Cross-Mint Search</h3>
      <form className="inline-form mobile-stack" onSubmit={onSearch}>
        <input
          value={objectId}
          onChange={(event) => setObjectId(event.target.value)}
          placeholder="Enter object ID"
          className="mono mobile-full"
        />
        <button type="submit" disabled={loading} className="mobile-full">Search</button>
      </form>

      {message ? <p className="helper-text error-text">{message}</p> : null}

      <div className="scroll-list">
        {results.map((result) => {
          const crossMint = result.license_id !== operatorLicense
          const isOpen = expanded === result.object_id
          return (
            <article
              key={result.object_id}
              className="search-result tappable"
              onClick={() => setExpanded((current) => current === result.object_id ? '' : result.object_id)}
              role="button"
              tabIndex={0}
              onKeyDown={(event) => {
                if (event.key === 'Enter' || event.key === ' ') {
                  event.preventDefault()
                  setExpanded((current) => current === result.object_id ? '' : result.object_id)
                }
              }}
            >
              <header>
                <StatusBadge state={result.object_state} />
                <span className="tag">{crossMint ? `Cross-mint: ${result.license_id}` : 'Same mint'}</span>
              </header>
              <p className="mono">{result.object_id}</p>
              {isOpen ? (
                <>
                  <p className="helper-text">Composite: {result.composite_hash}</p>
                  <p className="helper-text">Registry time: {new Date(result.iss_timestamp).toLocaleString()}</p>
                </>
              ) : null}
            </article>
          )
        })}
      </div>
    </section>
  )
}
