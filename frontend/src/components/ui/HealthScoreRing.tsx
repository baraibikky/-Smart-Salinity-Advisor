// src/components/ui/HealthScoreRing.tsx
// Semicircle gauge for health score 0-100.
import { healthScoreColour } from '../../utils/salinity'

interface Props {
  score: number
  size?: number
}

export default function HealthScoreRing({ score, size = 120 }: Props) {
  const r = 40
  const cx = 50
  const cy = 50
  const circumference = Math.PI * r        // semicircle
  const progress = Math.max(0, Math.min(100, score))
  const strokeDash = (progress / 100) * circumference
  const colour = healthScoreColour(score)

  // Map colour class to hex for SVG
  const hexMap: Record<string, string> = {
    'text-green-400':  '#4ade80',
    'text-yellow-400': '#facc15',
    'text-orange-400': '#fb923c',
    'text-red-400':    '#f87171',
  }
  const stroke = hexMap[colour] ?? '#6b7280'

  return (
    <div className="flex flex-col items-center gap-1">
      <svg width={size} height={size / 2 + 20} viewBox="0 0 100 60">
        {/* Track */}
        <path
          d={`M10,50 A${r},${r} 0 0,1 90,50`}
          fill="none"
          stroke="#1e3a8a"
          strokeWidth="10"
          strokeLinecap="round"
        />
        {/* Progress */}
        <path
          d={`M10,50 A${r},${r} 0 0,1 90,50`}
          fill="none"
          stroke={stroke}
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={`${strokeDash} ${circumference}`}
          style={{ transition: 'stroke-dasharray 0.6s ease' }}
        />
        {/* Score text */}
        <text
          x={cx} y={55}
          textAnchor="middle"
          fontSize="18"
          fontWeight="bold"
          fill={stroke}
        >
          {score}
        </text>
      </svg>
      <span className="text-xs text-slate-400">Health Score / 100</span>
    </div>
  )
}
