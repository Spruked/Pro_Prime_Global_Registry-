import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import TrustFooter from '../components/TrustFooter'

const tabs = [
  { id: 'purpose', label: 'Purpose' },
  { id: 'structure', label: 'Structure' },
  { id: 'operations', label: 'Operations' },
  { id: 'verification', label: 'Verification' }
]

export default function LandingPage() {
  const [activeTab, setActiveTab] = useState('purpose')

  useEffect(() => {
    document.title = 'certsig.com | Pro Prime Object Preservation Registry'
  }, [])

  return (
    <main className="surface landing-surface registry-surface">
      <section className="panel container landing-terminal registry-terminal">
        <header className="landing-top-band registry-top-band">
          <img src="/logoproprimereg.png" alt="Pro Prime Global Registry" className="landing-logo" />
          <div className="landing-brand-block">
            <p className="landing-kicker">certsig.com</p>
            <h1 className="landing-title">The Pro Prime Object Preservation Registry</h1>
            <p className="helper-text landing-copy">Purpose, Structure, and Operational Model</p>
          </div>
        </header>

        <nav className="registry-tab-nav" aria-label="Registry sections">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              type="button"
              className={activeTab === tab.id ? 'active' : ''}
              onClick={() => setActiveTab(tab.id)}
            >
              {tab.label}
            </button>
          ))}
        </nav>

        {activeTab === 'purpose' ? (
          <section className="registry-tab-panel">
            <p>
              The Pro Prime Object Preservation Registry is a cryptographically anchored, object-centric
              preservation system designed to maintain permanent authenticity, provenance, and integrity records for
              physical and digital objects.
            </p>
            <p>
              The registry exists to solve a fundamental problem: objects lose their history, and history loses its proof.
            </p>
            <div className="registry-card-grid">
              <article className="registry-card">
                <h3>Authenticity</h3>
                <p>Proof that an object is real, original, and unaltered.</p>
              </article>
              <article className="registry-card">
                <h3>Provenance</h3>
                <p>The documented chain of custody and origin.</p>
              </article>
              <article className="registry-card">
                <h3>Preservation State</h3>
                <p>The object&apos;s identity and metadata at the time of registration.</p>
              </article>
              <article className="registry-card">
                <h3>Verification Access</h3>
                <p>A public gateway for confirming authenticity.</p>
              </article>
            </div>
            <p className="registry-emphasis">
              Purpose: create a permanent, tamper-proof truth layer for any object that requires long-term trust.
            </p>
          </section>
        ) : null}

        {activeTab === 'structure' ? (
          <section className="registry-tab-panel">
            <p>
              The Pro Prime Registry is a blockchain-anchored object identity system. It is not a token platform,
              not a marketplace, and not a financial instrument.
            </p>
            <div className="registry-list-wrap">
              <p className="landing-section-label">What The Registry Is</p>
              <ul>
                <li>A global authenticity ledger</li>
                <li>A permanent preservation archive</li>
                <li>A verification authority</li>
                <li>A cryptographic fingerprinting system</li>
                <li>A zero-trust validation gateway</li>
              </ul>
            </div>
            <div className="registry-list-wrap">
              <p className="landing-section-label">What Goes Into A Registry Record</p>
              <ol>
                <li>Object identity data: cryptographic hash, category, description, unique registry ID.</li>
                <li>Authenticity metadata: origin, creator or issuing authority, certifications, signatures.</li>
                <li>Preservation snapshot: timestamp, condition state, documents, optional media.</li>
                <li>Chain-of-custody (optional): ownership history, transfer events, custodial notes.</li>
                <li>Ledger anchoring data: transaction reference, hash anchor, verification endpoint.</li>
              </ol>
            </div>
          </section>
        ) : null}

        {activeTab === 'operations' ? (
          <section className="registry-tab-panel">
            <p className="landing-section-label">Four-Stage Operational Model</p>
            <ol className="registry-flow-list">
              <li>
                <span>Object Registration</span>
                <p>The object is fingerprinted using cryptographic hashing. No private data is stored.</p>
              </li>
              <li>
                <span>Record Construction</span>
                <p>A preservation record is assembled with identity, authenticity, and metadata fields.</p>
              </li>
              <li>
                <span>Blockchain Anchoring</span>
                <p>The record hash is anchored to the Pro Prime ledger, creating a tamper-proof entry.</p>
              </li>
              <li>
                <span>Public Verification</span>
                <p>Anyone can verify authenticity, integrity, provenance, and preservation status.</p>
              </li>
            </ol>
            <p>
              The system is designed for long-term archival integrity, institutional trust, and global accessibility.
            </p>
          </section>
        ) : null}

        {activeTab === 'verification' ? (
          <section className="registry-tab-panel">
            <h2 className="landing-hero">Global Object Verification</h2>
            <p>Verify the authenticity, ownership, and integrity of registered digital objects.</p>
            <p className="helper-text">
              Each record is cryptographically sealed, time-bound, and independently verifiable.
            </p>
            <div className="registry-verify-actions">
              <span className="status-indicator status-warn">Awaiting Input</span>
              <Link className="button-link landing-enter" to="/verify">Verify Object ID</Link>
              <Link className="button-link landing-enter secondary" to="/verify">Scan QR</Link>
            </div>
            <section className="panel registry-preview-card">
              <h3>Verification card</h3>
              <p>Enter an object ID or scan a QR code to verify provenance.</p>
              <p className="helper-text">
                All records are cryptographically signed, time-bound, and verifiable without trust.
              </p>
            </section>
          </section>
        ) : null}

        <div className="landing-links">
          <Link className="subtle-link" to="/login">Operator Access</Link>
          <Link className="subtle-link" to="/admin-login">Authority Access</Link>
        </div>
      </section>
      <TrustFooter />
    </main>
  )
}
