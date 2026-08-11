// src/components/map/FieldDetailPanel.tsx
// Right slide-over panel showing full per-field agent outputs.
import { useTranslation } from 'react-i18next'
import type { FieldDashboardEntry } from '../../types'
import SalinityBadge from '../ui/SalinityBadge'
import AlertBadge from '../ui/AlertBadge'
import AIAdvisoryCard from '../ui/AIAdvisoryCard'
import HealthScoreRing from '../ui/HealthScoreRing'
import SalinityTrendChart from '../charts/SalinityTrendChart'
import { formatEC, formatCostINR, trendIcon } from '../../utils/salinity'

interface Props {
  entry: FieldDashboardEntry | null
  onClose: () => void
}

export default function FieldDetailPanel({ entry, onClose }: Props) {
  const { t } = useTranslation()

  if (!entry) return null

  const sr   = entry.salinity_report
  const cr   = entry.crop_recommendation
  const ip   = entry.irrigation_plan
  const ar   = entry.alert_record

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/50 backdrop-blur-sm"
        onClick={onClose}
      />

      {/* Panel */}
      <div className="relative z-10 w-full max-w-md bg-[#061235] border-l border-[#1e3a8a] overflow-y-auto shadow-2xl">
        {/* Header */}
        <div className="sticky top-0 bg-[#061235] border-b border-[#1e3a8a] p-4 flex items-center justify-between">
          <div>
            <h2 className="text-white font-semibold">{entry.field_name}</h2>
            <p className="text-slate-400 text-sm">{entry.district}</p>
          </div>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-white p-1 rounded transition-colors text-xl"
          >
            ✕
          </button>
        </div>

        <div className="p-4 space-y-4">
          {/* Health score + EC */}
          <div className="flex items-center justify-around">
            <HealthScoreRing score={entry.health_score} />
            <div className="text-center space-y-2">
              <div>
                <p className="text-xs text-slate-400 mb-1">{t('salinity_class')}</p>
                <SalinityBadge cls={entry.salinity_class} />
              </div>
              <div>
                <p className="text-xs text-slate-400 mb-1">{t('ec_value')}</p>
                <span className="text-white font-mono font-semibold">{formatEC(entry.ec_value)}</span>
                <span className="ml-2 text-slate-400">{trendIcon(entry.trend)}</span>
              </div>
              {entry.intrusion_flag && (
                <span className="text-xs bg-purple-500/20 text-purple-300 px-2 py-0.5 rounded">
                  🌊 Intrusion Detected
                </span>
              )}
              <AlertBadge level={entry.alert_level} />
            </div>
          </div>

          {/* Trend sparkline */}
          {entry.trend_sparkline?.length > 0 && (
            <SalinityTrendChart data={entry.trend_sparkline} />
          )}

          {/* LLM Salinity Summary */}
          {sr?.llm_summary && (
            <AIAdvisoryCard text={sr.llm_summary} isFallback={sr.llm_fallback} title="Salinity Assessment" />
          )}

          {/* Top crops */}
          {cr?.top_crops?.length > 0 && (
            <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/50 p-4">
              <h3 className="text-sm font-semibold text-slate-200 mb-3">🌾 {t('top_crops')}</h3>
              <div className="space-y-2">
                {cr.top_crops.slice(0, 5).map((crop, i) => (
                  <div key={crop.name} className="flex items-start justify-between text-sm">
                    <div>
                      <span className="text-slate-400 text-xs mr-1">{i + 1}.</span>
                      <span className="text-white font-medium">{crop.name}</span>
                      <span className={`ml-2 text-xs px-1.5 py-0.5 rounded ${
                        crop.market_value === 'High' ? 'bg-green-500/20 text-green-300'
                        : crop.market_value === 'Medium' ? 'bg-yellow-500/20 text-yellow-300'
                        : 'bg-slate-600/50 text-slate-400'
                      }`}>
                        {crop.market_value}
                      </span>
                    </div>
                    <span className="text-xs text-slate-500 ml-2 text-right">{crop.ec_tolerance_range}</span>
                  </div>
                ))}
              </div>
              {cr.llm_advisory && (
                <div className="mt-3 pt-3 border-t border-[#1e3a8a]">
                  <AIAdvisoryCard text={cr.llm_advisory} isFallback={cr.llm_fallback} title="Crop Advisory" />
                </div>
              )}
            </div>
          )}

          {/* Irrigation */}
          {ip?.irrigation_method && (
            <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/50 p-4">
              <h3 className="text-sm font-semibold text-slate-200 mb-3">💧 {t('irrigation_method')}</h3>
              <p className="text-white font-medium">{ip.irrigation_method}</p>
              <p className="text-slate-400 text-sm mt-1">{ip.irrigation_notes}</p>
              <p className="text-xs text-slate-500 mt-1">
                {t('leaching_fraction')}: {ip.leaching_fraction_pct}%
              </p>
            </div>
          )}

          {/* Reclamation plan */}
          {ip?.reclamation_steps?.length > 0 && (
            <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/50 p-4">
              <h3 className="text-sm font-semibold text-slate-200 mb-3">🏗 {t('reclamation_plan')}</h3>
              <div className="space-y-2">
                {ip.reclamation_steps.map((step, i) => (
                  <div key={i} className="flex items-start justify-between text-sm border-b border-[#1e3a8a]/50 pb-2 last:border-0">
                    <div>
                      <span className="text-xs text-[#0F62FE] font-medium">Yr {step.year}</span>
                      <span className="text-slate-300 ml-2">{step.action}</span>
                    </div>
                    <span className="text-xs text-slate-400 ml-2 shrink-0">{formatCostINR(step.cost_inr)}</span>
                  </div>
                ))}
              </div>
              <div className="mt-3 pt-3 border-t border-[#1e3a8a] flex justify-between text-sm">
                <span className="text-slate-400">{t('total_cost')}</span>
                <span className="text-white font-semibold">{formatCostINR(ip.total_cost_inr)}</span>
              </div>
              <p className="text-xs text-slate-500 mt-1">{t('timeline')}: {ip.timeline_months} {t('months')}</p>
              {ip.llm_action_plan && (
                <div className="mt-3">
                  <AIAdvisoryCard text={ip.llm_action_plan} isFallback={ip.llm_fallback} title="Reclamation Plan" />
                </div>
              )}
            </div>
          )}

          {/* Alert */}
          {ar?.alert_level && !ar.suppressed && (
            <div className={`rounded-xl border p-4 ${
              ar.alert_level === 'CRITICAL' ? 'border-red-500/40 bg-red-500/10'
              : ar.alert_level === 'WARNING' ? 'border-yellow-500/40 bg-yellow-500/10'
              : 'border-blue-500/40 bg-blue-500/10'
            }`}>
              <div className="flex items-center gap-2 mb-2">
                <AlertBadge level={ar.alert_level} />
                <span className="text-xs text-slate-400">{ar.trigger}</span>
              </div>
              <p className="text-sm text-slate-200">{ar.message_en}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
