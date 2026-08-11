// src/components/ui/AlertBadge.tsx
import type { AlertLevel } from '../../types'
import { ALERT_BG, ALERT_COLOURS } from '../../utils/salinity'
import { alertIcon } from '../../utils/salinity'

interface Props { level: AlertLevel | null }

export default function AlertBadge({ level }: Props) {
  if (!level) return null
  const colour = ALERT_COLOURS[level] ?? 'text-slate-400'
  const bg     = ALERT_BG[level]     ?? 'bg-slate-500/20 border-slate-500/50'
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded border text-xs font-semibold ${bg} ${colour}`}>
      {alertIcon(level)} {level}
    </span>
  )
}
