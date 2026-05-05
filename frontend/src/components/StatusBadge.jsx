const STATE_MAP = {
  ACTIVE: { label: 'VERIFIED', className: 'ok' },
  ANCHORED: { label: 'ANCHORED', className: 'ok' },
  DISPUTED: { label: 'DISPUTED', className: 'warn' },
  INVALID: { label: 'INVALID', className: 'bad' },
  FROZEN: { label: 'FROZEN', className: 'frozen' },
  PENDING_VERIFICATION: { label: 'PENDING', className: 'pending' },
  VERIFIED: { label: 'VERIFIED', className: 'ok' }
}

export default function StatusBadge({ state }) {
  const current = STATE_MAP[state] ?? { label: state ?? 'UNKNOWN', className: 'pending' }
  return (
    <span className={`status-badge ${current.className}`}>
      {current.label}
    </span>
  )
}
