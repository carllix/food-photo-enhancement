import type { ReactNode } from 'react'

type Props = {
  label: string
  src: string | null
  histogram?: number[]
  children?: ReactNode
}

export function PhotoPanel({ label, src, histogram, children }: Props) {
  const peak = histogram ? Math.max(...histogram) : 1
  return (
    <figure className="slot">
      <figcaption>{label}</figcaption>
      <div className="slot-stage">
        {src ? <img src={src} alt={`${label}`} /> : children}
      </div>
      <svg className="histogram" viewBox="0 0 64 24" preserveAspectRatio="none"
        role="img" aria-label={`${label}: brightness histogram, dark on the left and bright on the right`}>
        {histogram?.map((value, i) => (
          <rect key={i} x={i} width={1} y={24 - (value / peak) * 24} height={(value / peak) * 24} />
        ))}
      </svg>
    </figure>
  )
}
