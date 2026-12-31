import type { HTMLAttributes } from 'react'

import './Card.css'

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  variant?: 'default' | 'glass'
}

function Card({
  variant = 'default',
  className = '',
  children,
  ...props
}: CardProps) {
  return (
    <div
      {...props}
      className={`ui-card ui-card--${variant} ${className}`}
    >
      {children}
    </div>
  )
}

export default Card