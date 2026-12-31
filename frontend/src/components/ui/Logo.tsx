import './Logo.css'

interface LogoProps {
  variant?: 'default' | 'icon'
  tone?: 'default' | 'inverse'
}

function Logo({
  variant = 'default',
  tone = 'default',
}: LogoProps) {
  return (
    <span className={`logo logo--${tone}`}>
      <img
        className="logo__image"
        src="/logo.svg"
        alt={variant === 'icon' ? 'SkyWatch' : ''}
      />

      {variant === 'default' && (
        <span className="logo__text">SkyWatch</span>
      )}
    </span>
  )
}

export default Logo