// src/components/ui/SalinityBadge.tsx
import type { SalinityClass } from '../../types'
import { SALINITY_BG } from '../../utils/salinity'

interface Props {
  cls: SalinityClass
  size?: 'sm' | 'md'
}

export default function SalinityBadge({ cls, size = 'md' }: Props) {
  const base = SALINITY_BG[cls] ?? 'bg-slate-500/20 text-slate-300'
  const text = size === 'sm' ? 'text-xs' : 'text-sm'
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded font-medium ${text} ${base}`}>
      {cls}
    </span>
  )
}
