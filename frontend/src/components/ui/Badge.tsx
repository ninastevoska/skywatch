import type { ReactNode } from 'react'

import './Badge.css'

interface BadgeProps {
  children: ReactNode
  variant?: 'neutral' | 'success' | 'warning' | 'error' | 'info'
}

function Badge({
  children,
  variant = 'neutral',
}: BadgeProps) {
  return (
    <span className={`ui-badge ui-badge--${variant}`}>
      {children}
    </span>
  )
}

export default Badge