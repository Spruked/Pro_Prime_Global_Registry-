export default function RegistrySeal({ variant = 'symbol', size = 36 }) {
  const logoSrc = '/logoproprimereg.png'

  if (variant === 'lockup') {
    const width = Math.max(size * 8, 240)
    return (
      <img
        src={logoSrc}
        alt="Pro Prime Global Registry"
        width={width}
        className="registry-lockup-image"
      />
    )
  }

  return (
    <img
      src={logoSrc}
      alt="Pro Prime Global Registry"
      width={size}
      className="registry-symbol"
    />
  )
}
