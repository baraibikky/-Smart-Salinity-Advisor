// src/pages/ReclamationPlan.tsx
// Multi-year reclamation schedule, cost breakdown and irrigation advisory per field.
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { fetchFields, fetchIrrigationPlan } from '../api/crops'
import AIAdvisoryCard from '../components/ui/AIAdvisoryCard'
import SalinityBadge from '../components/ui/SalinityBadge'
import LoadingSpinner from '../components/ui/LoadingSpinner'
import ErrorCard from '../components/ui/ErrorCard'
import { formatCostINR } from '../utils/salinity'
import type { ReclamationStep } from '../types'

export default function ReclamationPlan() {
  const { t } = useTranslation()
  const [selectedFieldId, setSelectedFieldId] = useState('')

  const { data: fieldsData } = useQuery({
    queryKey: ['fields'],
    queryFn:  () => fetchFields(),
    staleTime: 300_000,
  })

  const { data: planData, isLoading: planLoading, isError: planError, error: planErr } = useQuery({
    queryKey: ['irrigation-plan', selectedFieldId],
    queryFn:  () => fetchIrrigationPlan(selectedFieldId),
    enabled:  !!selectedFieldId,
    staleTime: 60_000,
  })

  const fields = fieldsData?.fields ?? []
  const plan   = planData?.irrigation_plan ?? planData  // backend may wrap or not

  // Group reclamation steps by year for timeline display
  const stepsByYear: Record<number, ReclamationStep[]> = {}
  if (plan?.reclamation_steps) {
    for (const step of plan.reclamation_steps) {
      if (!stepsByYear[step.year]) stepsByYear[step.year] = []
      stepsByYear[step.year].push(step)
    }
  }

  return (
    <div className="space-y-5">
      {/* Header */}
      <div>
        <h1 className="text-xl font-semibold text-white">{t('nav_reclamation')}</h1>
        <p className="text-sm text-slate-400">
          Multi-year land reclamation schedule · {t('simulated_data_note')}
        </p>
      </div>

      {/* Field selector */}
      <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/40 p-4">
        <label className="block text-xs text-slate-400 uppercase tracking-wider font-medium mb-2">
          Select Field
        </label>
        <select
          value={selectedFieldId}
          onChange={(e) => setSelectedFieldId(e.target.value)}
          className="w-full sm:w-96 bg-[#061235] border border-[#1e3a8a] rounded px-3 py-2 text-sm text-white focus:outline-none focus:border-[#0F62FE]"
        >
          <option value="">Choose a field to view its reclamation plan…</option>
          {fields.map((f: { _id: string; name: string; district: string }) => (
            <option key={f._id} value={f._id}>{f.name} ({f.district})</option>
          ))}
        </select>
      </div>

      {!selectedFieldId && (
        <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/20 p-16 text-center">
          <p className="text-4xl mb-3">🏗</p>
          <p className="text-slate-300 font-medium">Select a field to view its reclamation plan</p>
          <p className="text-slate-500 text-sm mt-1">
            Each field has an AI-generated multi-year soil restoration schedule
          </p>
        </div>
      )}

      {planLoading && <LoadingSpinner label="Loading reclamation plan..." />}
      {planError   && <ErrorCard message={(planErr as Error).message} />}

      {plan && (
        <div className="space-y-5">
          {/* Summary cards */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/60 p-4">
              <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Irrigation Method</p>
              <p className="text-white font-semibold">{plan.irrigation_method}</p>
              <p className="text-slate-400 text-xs mt-1">{plan.irrigation_notes}</p>
            </div>
            <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/60 p-4">
              <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">{t('leaching_fraction')}</p>
              <p className="text-2xl font-mono font-bold text-[#0F62FE]">
                {plan.leaching_fraction_pct}<span className="text-sm text-slate-400">%</span>
              </p>
              <p className="text-slate-500 text-xs mt-1">of applied water for salt leaching</p>
            </div>
            <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/60 p-4">
              <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">{t('total_cost')}</p>
              <p className="text-2xl font-mono font-bold text-green-400">
                {formatCostINR(plan.total_cost_inr)}
              </p>
              <p className="text-slate-500 text-xs mt-1">
                over {plan.timeline_months} {t('months')}
              </p>
            </div>
          </div>

          {/* Year-by-year timeline */}
          {Object.keys(stepsByYear).length > 0 && (
            <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/40 p-4">
              <h3 className="text-sm font-semibold text-slate-200 mb-4">📅 Year-by-Year Timeline</h3>
              <div className="relative">
                {/* Vertical line */}
                <div className="absolute left-4 top-0 bottom-0 w-px bg-[#1e3a8a]" />
                <div className="space-y-6 pl-10">
                  {Object.entries(stepsByYear)
                    .sort(([a], [b]) => parseInt(a) - parseInt(b))
                    .map(([year, steps]) => (
                      <div key={year} className="relative">
                        {/* Year dot */}
                        <div className="absolute -left-6 top-1 w-4 h-4 rounded-full bg-[#0F62FE] border-2 border-[#001141] flex items-center justify-center">
                          <div className="w-1.5 h-1.5 rounded-full bg-white" />
                        </div>
                        <div>
                          <p className="text-sm font-semibold text-[#0F62FE] mb-2">Year {year}</p>
                          <div className="space-y-2">
                            {steps.map((step, i) => (
                              <div
                                key={i}
                                className="rounded-lg bg-[#061235] border border-[#1e3a8a] p-3 flex items-start justify-between gap-3"
                              >
                                <div className="flex-1">
                                  <p className="text-sm text-slate-200">{step.action}</p>
                                  {step.notes && (
                                    <p className="text-xs text-slate-500 mt-0.5">{step.notes}</p>
                                  )}
                                </div>
                                <span className="text-sm font-mono text-green-400 shrink-0">
                                  {formatCostINR(step.cost_inr)}
                                </span>
                              </div>
                            ))}
                          </div>
                        </div>
                      </div>
                    ))}
                </div>
              </div>

              {/* Total */}
              <div className="mt-4 pt-4 border-t border-[#1e3a8a] flex justify-between items-center">
                <span className="text-sm text-slate-400">Total Investment</span>
                <span className="text-lg font-mono font-bold text-green-400">
                  {formatCostINR(plan.total_cost_inr)}
                </span>
              </div>
            </div>
          )}

          {/* All steps table (compact) */}
          {plan.reclamation_steps?.length > 0 && (
            <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/40 overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-[#1e3a8a] text-slate-400 text-xs uppercase tracking-wider">
                    <th className="text-left p-3">{t('year')}</th>
                    <th className="text-left p-3">{t('action')}</th>
                    <th className="text-right p-3">{t('cost_inr')}</th>
                  </tr>
                </thead>
                <tbody>
                  {plan.reclamation_steps.map((step: ReclamationStep, i: number) => (
                    <tr key={i} className="border-b border-[#1e3a8a]/40 hover:bg-[#0a1f5c]/60">
                      <td className="p-3 text-[#0F62FE] font-semibold">{step.year}</td>
                      <td className="p-3">
                        <p className="text-slate-200">{step.action}</p>
                        {step.notes && <p className="text-slate-500 text-xs mt-0.5">{step.notes}</p>}
                      </td>
                      <td className="p-3 text-right font-mono text-green-400">
                        {formatCostINR(step.cost_inr)}
                      </td>
                    </tr>
                  ))}
                  <tr className="bg-[#061235]">
                    <td className="p-3 font-semibold text-slate-300" colSpan={2}>Total</td>
                    <td className="p-3 text-right font-mono font-bold text-green-300">
                      {formatCostINR(plan.total_cost_inr)}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          )}

          {/* AI Action Plan */}
          {plan.llm_action_plan && (
            <AIAdvisoryCard
              text={plan.llm_action_plan}
              isFallback={plan.llm_fallback}
              title="AI Reclamation Action Plan"
            />
          )}
        </div>
      )}

      <p className="text-xs text-slate-600 italic">{t('disclaimer')}</p>
    </div>
  )
}
