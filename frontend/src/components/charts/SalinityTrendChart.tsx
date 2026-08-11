// src/components/charts/SalinityTrendChart.tsx
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine,
} from 'recharts'
import type { TrendPoint } from '../../types'

interface Props {
  data: TrendPoint[]
  fieldName?: string
}

export default function SalinityTrendChart({ data, fieldName }: Props) {
  const chartData = data.map((d) => ({
    time: new Date(d.timestamp).toLocaleDateString('en-IN', { month: 'short', day: 'numeric' }),
    ec:   d.ec_value,
  }))

  // Downsample to max 30 points for readability
  const step = Math.max(1, Math.floor(chartData.length / 30))
  const sampled = chartData.filter((_, i) => i % step === 0)

  return (
    <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/50 p-4">
      <p className="text-xs text-slate-400 font-medium mb-3 uppercase tracking-wider">
        {fieldName ? `${fieldName} — ` : ''}EC Trend (dS/m)
      </p>
      <ResponsiveContainer width="100%" height={180}>
        <LineChart data={sampled} margin={{ top: 4, right: 8, bottom: 4, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e3a8a" />
          <XAxis
            dataKey="time"
            tick={{ fontSize: 10, fill: '#94a3b8' }}
            tickLine={false}
            interval="preserveStartEnd"
          />
          <YAxis
            tick={{ fontSize: 10, fill: '#94a3b8' }}
            tickLine={false}
            axisLine={false}
            width={32}
          />
          <Tooltip
            contentStyle={{ background: '#0a1f5c', border: '1px solid #1e3a8a', borderRadius: 8 }}
            labelStyle={{ color: '#94a3b8', fontSize: 11 }}
            itemStyle={{ color: '#60a5fa', fontSize: 12 }}
            formatter={(v: unknown) => [`${(v as number).toFixed(1)} dS/m`, 'EC']}
          />
          {/* Alert threshold reference lines */}
          <ReferenceLine y={4}  stroke="#eab308" strokeDasharray="4 2" label={{ value: 'Mild', position: 'right', fontSize: 9, fill: '#eab308' }} />
          <ReferenceLine y={8}  stroke="#ef4444" strokeDasharray="4 2" label={{ value: 'High', position: 'right', fontSize: 9, fill: '#ef4444' }} />
          <ReferenceLine y={16} stroke="#7c3aed" strokeDasharray="4 2" label={{ value: 'V.High', position: 'right', fontSize: 9, fill: '#7c3aed' }} />
          <Line
            type="monotone"
            dataKey="ec"
            stroke="#0F62FE"
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 4, fill: '#0F62FE' }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
