import { useMemo, useState } from 'react'

import StatusBadge from './StatusBadge'

function compactHash(hash) {
  if (!hash) return ''
  if (hash.length <= 18) return hash
  return `${hash.slice(0, 10)}...${hash.slice(-8)}`
}

export default function VerifyCard({ data, loading, error }) {
  const [copied, setCopied] = useState(false)

  const stateLabel = useMemo(() => {
    if (!data) return 'PENDING_VERIFICATION'
    return data.object_state
  }, [data])

  const onCopyHash = async () => {
    if (!data?.composite_hash) return
    try {
      await navigator.clipboard.writeText(data.composite_hash)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1200)
    } catch {
      setCopied(false)
    }
  }

  if (loading) {
    return <section className="panel verify-card">Checking registry proof...</section>
  }

  if (error) {
    return (
      <section className="panel verify-card error-card">
        <h3>Unable to verify</h3>
        <p>{error}</p>
      </section>
    )
  }

  if (!data) {
    return (
      <section className="panel verify-card">
        <h3>Verification card</h3>
        <p>Enter an object ID or scan a QR code to verify provenance.</p>
      </section>
    )
  }

  return (
    <section className="panel verify-card">
      <div className="verify-header">
        <StatusBadge state={stateLabel} />
      </div>
      <dl className="verify-grid verify-stack">
        <div><dt>Object ID</dt><dd>{data.object_id}</dd></div>
        <div><dt>Mint</dt><dd>{data.license_id}</dd></div>
        <div><dt>NFT Type</dt><dd>{data.nft_type}</dd></div>
        <div>
          <dt>Composite</dt>
          <dd>
            <button type="button" className="hash-button mono" onClick={onCopyHash} title={data.composite_hash}>
              {compactHash(data.composite_hash)}
            </button>
          </dd>
        </div>
        <div><dt>Anchored</dt><dd>{data.block_number ? `Block #${data.block_number} on ${data.chain ?? 'Unknown'}` : 'Pending anchor'}</dd></div>
        <div><dt>Issued</dt><dd>{new Date(data.issued_timestamp).toLocaleString()}</dd></div>
        <div><dt>Verified</dt><dd>{new Date(data.iss_timestamp).toLocaleString()}</dd></div>
      </dl>
      <p className="helper-text">{copied ? 'Composite hash copied.' : 'Tap hash to copy full value.'}</p>
      <div className="verify-actions mobile-stack">
        <button type="button" onClick={onCopyHash} className="full-button">{copied ? 'Copied' : 'Copy Hash'}</button>
        <a
          className={`button-link full-button ${data.tx_hash ? '' : 'disabled'}`}
          href={data.tx_hash ? `https://explorer.example/tx/${data.tx_hash}` : '#'}
          onClick={(event) => {
            if (!data.tx_hash) event.preventDefault()
          }}
          target="_blank"
          rel="noreferrer"
        >
          View on Chain
        </a>
      </div>
    </section>
  )
}
