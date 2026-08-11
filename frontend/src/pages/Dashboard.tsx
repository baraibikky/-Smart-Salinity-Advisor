// src/pages/Dashboard.tsx
// Main dashboard — Leaflet map + district summary cards + trend chart + agent panel.
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { fetchDashboard } from '../api/dashboard'
import DistrictMap from '../components/map/DistrictMap'
import FieldDetailPanel from '../components/map/FieldDetailPanel'
import SalinityTrendChart from '../components/charts/SalinityTrendChart'
import AgentStatusPanel from '../components/agents/AgentStatusPanel'
import AIAdvisoryCard from '../components/ui/AIAdvisoryCard'
import SalinityBadge from '../components/ui/SalinityBadge'
import AlertBadge from '../components/ui/AlertBadge'
import LoadingSpinner from '../components/ui/LoadingSpinner'
import ErrorCard from '../components/ui/ErrorCard'
import HealthScoreRing from '../components/ui/HealthScoreRing'
import { formatEC, trendIcon, healthScoreColour } from '../utils/salinity'
import type { FieldDashboardEntry } from '../types'

const DISTRICTS = ['All', 'Bhavnagar', 'Jamnagar', 'Kutch']

export default function Dashboard() {
  const { t } = useTranslation()
  const [district, setDistrict] = useState<string | undefined>(undefined)
  const [selectedFieldId, setSelectedFieldId] = useState<string | null>(null)
  const [refreshKey, setRefreshKey] = useState(false)

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ['dashboard', district, refreshKey],
    queryFn: () => fetchDashboard(district, false),
    staleTime: 60_000,
  })

  const selectedEntry: FieldDashboardEntry | null =
    data?.fields.find((f) => f.field_id === selectedFieldId) ?? null

  // Aggregate agent statuses from first field (all fields run same pipeline)
  const agentStatuses = data?.fields[0]?.agent_statuses

  if (isLoading) return <LoadingSpinner label="Loading dashboard..." />
  if (isError)   return <ErrorCard message={(error as Error).message} onRetry={() => refetch()} />

  const fields   = data?.fields ?? []
  const summaries = data?.district_summaries ?? []

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-white">{t('nav_dashboard')}</h1>
          <p className="text-sm text-slate-400">
            {fields.length} fields monitored · {summaries.length} districts
            {data?.is_demo_data && (
              <span className="ml-2 text-xs bg-yellow-500/20 text-yellow-400 px-2 py-0.5 rounded">
                DEMO DATA
              </span>
            )}
          </p>
        </div>

        {/* District filter */}
        <div className="flex items-center gap-2 flex-wrap">
          {DISTRICTS.map((d) => (
            <button
              key={d}
              onClick={() => setDistrict(d === 'All' ? undefined : d)}
              className={`px-3 py-1.5 rounded text-xs font-medium transition-colors ${
                (d === 'All' && !district) || d === district
                  ? 'bg-[#0F62FE] text-white'
                  : 'bg-[#0a1f5c] text-slate-300 hover:bg-[#1e3a8a]'
              }`}
            >
              {d}
            </button>
          ))}
          <button
            onClick={() => { setRefreshKey((k) => !k); refetch() }}
            className="px-3 py-1.5 rounded text-xs font-medium bg-[#0a1f5c] text-slate-400 hover:text-white hover:bg-[#1e3a8a] transition-colors"
          >
            ↻ Refresh
          </button>
        </div>
      </div>

      {/* District summary cards */}
      {summaries.length > 0 && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          {summaries.map((s) => (
            <div
              key={s.district}
              onClick={() => setDistrict(s.district)}
              className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/60 p-4 cursor-pointer hover:border-[#0F62FE]/60 transition-colors"
            >
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-sm font-semibold text-white">{s.district}</h3>
                <SalinityBadge cls={s.salinity_class} size="sm" />
              </div>
              <div className="flex items-end justify-between">
                <div>
                  <p className="text-xs text-slate-400">{t('ec_value')}</p>
                  <p className={`text-lg font-mono font-bold ${healthScoreColour(s.health_score)}`}>
                    {formatEC(s.avg_ec)}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-xs text-slate-500">{s.field_count} fields</p>
                  {s.critical_alerts > 0 && (
                    <p className="text-xs text-red-400 font-semibold mt-0.5">
                      🔴 {s.critical_alerts} critical
                    </p>
                  )}
                  {s.warning_alerts > 0 && (
                    <p className="text-xs text-yellow-400 mt-0.5">
                      🟡 {s.warning_alerts} warning
                    </p>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Map + Agent Panel */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2">
          <DistrictMap
            fields={fields}
            onFieldClick={(id) => setSelectedFieldId(id === selectedFieldId ? null : id)}
            selectedFieldId={selectedFieldId}
          />
        </div>
        <div>
          <AgentStatusPanel statuses={agentStatuses} />
        </div>
      </div>

      {/* Field summary table */}
      <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/40 overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-[#1e3a8a] text-slate-400 text-xs uppercase tracking-wider">
              <th className="text-left p-3">Field</th>
              <th className="text-left p-3">{t('district')}</th>
              <th className="text-left p-3">{t('ec_value')}</th>
              <th className="text-left p-3">{t('salinity_class')}</th>
              <th className="text-left p-3">{t('health_score')}</th>
              <th className="text-left p-3">Alert</th>
            </tr>
          </thead>
          <tbody>
            {fields.map((f) => (
              <tr
                key={f.field_id}
                onClick={() => setSelectedFieldId(f.field_id === selectedFieldId ? null : f.field_id)}
                className={`border-b border-[#1e3a8a]/40 cursor-pointer transition-colors ${
                  f.field_id === selectedFieldId
                    ? 'bg-[#0F62FE]/10'
                    : 'hover:bg-[#0a1f5c]/60'
                }`}
              >
                <td className="p-3 text-white font-medium">
                  {f.field_name}
                  {f.intrusion_flag && <span className="ml-1 text-xs text-purple-400">🌊</span>}
                </td>
                <td className="p-3 text-slate-400">{f.district}</td>
                <td className="p-3 font-mono text-slate-300">
                  {formatEC(f.ec_value)}{' '}
                  <span className="text-slate-500">{trendIcon(f.trend)}</span>
                </td>
                <td className="p-3"><SalinityBadge cls={f.salinity_class} size="sm" /></td>
                <td className="p-3">
                  <span className={`font-semibold ${healthScoreColour(f.health_score)}`}>
                    {f.health_score}
                  </span>
                </td>
                <td className="p-3">
                  <AlertBadge level={f.alert_level} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Trend charts for selected or first field */}
      {(selectedEntry ?? fields[0])?.trend_sparkline?.length > 0 && (
        <SalinityTrendChart
          data={(selectedEntry ?? fields[0]).trend_sparkline}
          fieldName={(selectedEntry ?? fields[0]).field_name}
        />
      )}

      {/* Executive summary */}
      {(selectedEntry ?? fields[0])?.llm_executive_summary && (
        <AIAdvisoryCard
          text={(selectedEntry ?? fields[0]).llm_executive_summary}
          isFallback={(selectedEntry ?? fields[0]).llm_fallback}
          title="Executive Summary"
        />
      )}

      {/* Field detail slide-over */}
      {selectedEntry && (
        <FieldDetailPanel
          entry={selectedEntry}
          onClose={() => setSelectedFieldId(null)}
        />
      )}
    </div>
  )
}
