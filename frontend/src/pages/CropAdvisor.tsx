// src/pages/CropAdvisor.tsx
// Filterable crop knowledge base + per-field AI recommendations.
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { fetchCrops, fetchFields, fetchCropRecommendation } from '../api/crops'
import AIAdvisoryCard from '../components/ui/AIAdvisoryCard'
import SalinityBadge from '../components/ui/SalinityBadge'
import LoadingSpinner from '../components/ui/LoadingSpinner'
import ErrorCard from '../components/ui/ErrorCard'
import { formatEC } from '../utils/salinity'
import type { Season, SalinityClass } from '../types'

const SEASONS: Array<Season | ''> = ['', 'Kharif', 'Rabi', 'Zaid']
const DISTRICTS = ['', 'Bhavnagar', 'Jamnagar', 'Kutch']

export default function CropAdvisor() {
  const { t } = useTranslation()
  const [ecMin, setEcMin]     = useState('')
  const [ecMax, setEcMax]     = useState('')
  const [season, setSeason]   = useState<Season | ''>('')
  const [district, setDistrict] = useState('')
  const [selectedFieldId, setSelectedFieldId] = useState('')

  const cropParams = {
    ec_min:   ecMin    ? parseFloat(ecMin)   : undefined,
    ec_max:   ecMax    ? parseFloat(ecMax)   : undefined,
    season:   season   || undefined,
    district: district || undefined,
  }

  const { data: cropsData, isLoading: cropsLoading, isError: cropsError, error: cropsErr } = useQuery({
    queryKey: ['crops', cropParams],
    queryFn:  () => fetchCrops(cropParams),
    staleTime: 120_000,
  })

  const { data: fieldsData } = useQuery({
    queryKey: ['fields'],
    queryFn:  () => fetchFields(),
    staleTime: 300_000,
  })

  const { data: recData, isLoading: recLoading } = useQuery({
    queryKey: ['crop-rec', selectedFieldId],
    queryFn:  () => fetchCropRecommendation(selectedFieldId),
    enabled:  !!selectedFieldId,
    staleTime: 60_000,
  })

  if (cropsLoading) return <LoadingSpinner label="Loading crops..." />
  if (cropsError)   return <ErrorCard message={(cropsErr as Error).message} />

  const crops  = cropsData?.crops ?? []
  const fields = fieldsData?.fields ?? []

  return (
    <div className="space-y-5">
      {/* Header */}
      <div>
        <h1 className="text-xl font-semibold text-white">{t('nav_crops')}</h1>
        <p className="text-sm text-slate-400">
          {cropsData?.count ?? 0} crops matched · {t('simulated_data_note')}
        </p>
      </div>

      {/* Filters */}
      <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/40 p-4">
        <p className="text-xs text-slate-400 uppercase tracking-wider font-medium mb-3">Filters</p>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {/* EC min */}
          <div>
            <label className="block text-xs text-slate-400 mb-1">EC Min (dS/m)</label>
            <input
              type="number"
              min={0}
              step={0.1}
              value={ecMin}
              onChange={(e) => setEcMin(e.target.value)}
              placeholder="0"
              className="w-full bg-[#061235] border border-[#1e3a8a] rounded px-3 py-1.5 text-sm text-white placeholder-slate-600 focus:outline-none focus:border-[#0F62FE]"
            />
          </div>
          {/* EC max */}
          <div>
            <label className="block text-xs text-slate-400 mb-1">EC Max (dS/m)</label>
            <input
              type="number"
              min={0}
              step={0.1}
              value={ecMax}
              onChange={(e) => setEcMax(e.target.value)}
              placeholder="any"
              className="w-full bg-[#061235] border border-[#1e3a8a] rounded px-3 py-1.5 text-sm text-white placeholder-slate-600 focus:outline-none focus:border-[#0F62FE]"
            />
          </div>
          {/* Season */}
          <div>
            <label className="block text-xs text-slate-400 mb-1">{t('filter_by_season')}</label>
            <select
              value={season}
              onChange={(e) => setSeason(e.target.value as Season | '')}
              className="w-full bg-[#061235] border border-[#1e3a8a] rounded px-3 py-1.5 text-sm text-white focus:outline-none focus:border-[#0F62FE]"
            >
              {SEASONS.map((s) => <option key={s} value={s}>{s || 'All Seasons'}</option>)}
            </select>
          </div>
          {/* District */}
          <div>
            <label className="block text-xs text-slate-400 mb-1">{t('filter_by_district')}</label>
            <select
              value={district}
              onChange={(e) => setDistrict(e.target.value)}
              className="w-full bg-[#061235] border border-[#1e3a8a] rounded px-3 py-1.5 text-sm text-white focus:outline-none focus:border-[#0F62FE]"
            >
              {DISTRICTS.map((d) => <option key={d} value={d}>{d || 'All Districts'}</option>)}
            </select>
          </div>
        </div>
      </div>

      {/* Field-specific recommendation */}
      <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/40 p-4">
        <p className="text-xs text-slate-400 uppercase tracking-wider font-medium mb-3">
          AI Recommendation for Field
        </p>
        <div className="flex items-center gap-3">
          <select
            value={selectedFieldId}
            onChange={(e) => setSelectedFieldId(e.target.value)}
            className="flex-1 bg-[#061235] border border-[#1e3a8a] rounded px-3 py-1.5 text-sm text-white focus:outline-none focus:border-[#0F62FE]"
          >
            <option value="">Select a field…</option>
            {fields.map((f: { _id: string; name: string; district: string }) => (
              <option key={f._id} value={f._id}>{f.name} ({f.district})</option>
            ))}
          </select>
        </div>

        {recLoading && <div className="mt-3"><LoadingSpinner label="Running AI analysis..." /></div>}
        {recData?.crop_recommendation && (
          <div className="mt-3 space-y-3">
            {/* Top 5 crops for field */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {recData.crop_recommendation.top_crops.slice(0, 6).map((crop, i) => (
                <div
                  key={crop.name}
                  className="flex items-start justify-between rounded-lg bg-[#061235] border border-[#1e3a8a] p-3"
                >
                  <div>
                    <div className="flex items-center gap-1.5">
                      <span className="text-slate-500 text-xs">{i + 1}.</span>
                      <span className="text-white text-sm font-medium">{crop.name}</span>
                    </div>
                    <p className="text-xs text-slate-400 mt-0.5">{crop.season} · {crop.ec_tolerance_range}</p>
                    <p className="text-xs text-slate-500 mt-0.5 line-clamp-2">{crop.notes}</p>
                  </div>
                  <div className="text-right shrink-0 ml-2">
                    <span className={`text-xs px-1.5 py-0.5 rounded font-medium ${
                      crop.market_value === 'High'   ? 'bg-green-500/20 text-green-300'
                      : crop.market_value === 'Medium' ? 'bg-yellow-500/20 text-yellow-300'
                      : 'bg-slate-600/50 text-slate-400'
                    }`}>
                      {crop.market_value}
                    </span>
                    <p className="text-xs text-slate-500 mt-1">
                      Score: {(crop.composite_score * 100).toFixed(0)}
                    </p>
                  </div>
                </div>
              ))}
            </div>
            <AIAdvisoryCard
              text={recData.crop_recommendation.llm_advisory}
              isFallback={recData.crop_recommendation.llm_fallback}
              title="Crop Advisory"
            />
          </div>
        )}
      </div>

      {/* Crop catalogue */}
      {crops.length === 0 ? (
        <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/40 p-12 text-center">
          <p className="text-3xl mb-2">🌾</p>
          <p className="text-slate-300">No crops match your filters</p>
          <p className="text-slate-500 text-sm mt-1">Try widening EC range or changing season</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {crops.map((crop) => (
            <div
              key={crop.id}
              className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/40 p-4 hover:border-[#0F62FE]/50 transition-colors"
            >
              {/* Crop header */}
              <div className="flex items-start justify-between mb-2">
                <div>
                  <h3 className="text-white font-semibold text-sm">{crop.name}</h3>
                  <p className="text-xs text-slate-500">
                    {crop.local_names.gu} / {crop.local_names.hi}
                  </p>
                </div>
                <span className={`text-xs px-2 py-0.5 rounded font-medium shrink-0 ${
                  crop.market_value_score >= 8 ? 'bg-green-500/20 text-green-300'
                  : crop.market_value_score >= 5 ? 'bg-yellow-500/20 text-yellow-300'
                  : 'bg-slate-600/50 text-slate-400'
                }`}>
                  {crop.market_value_score >= 8 ? '★ High'
                   : crop.market_value_score >= 5 ? 'Medium'
                   : 'Low'} Value
                </span>
              </div>

              {/* EC tolerance */}
              <div className="bg-[#061235] rounded-lg p-2 mb-3">
                <p className="text-xs text-slate-500 mb-1">EC Tolerance</p>
                <div className="flex items-center gap-2">
                  <span className="text-xs text-slate-300 font-mono">
                    {formatEC(crop.ec_tolerance_min)} – {formatEC(crop.ec_tolerance_max)}
                  </span>
                  <span className="text-xs text-slate-500">
                    (opt. {formatEC(crop.ec_optimal)})
                  </span>
                </div>
              </div>

              {/* Seasons */}
              <div className="flex flex-wrap gap-1 mb-2">
                {crop.seasons.map((s) => (
                  <span
                    key={s}
                    className="text-xs bg-[#0F62FE]/20 text-blue-300 px-1.5 py-0.5 rounded"
                  >
                    {s}
                  </span>
                ))}
              </div>

              {/* Districts */}
              <div className="flex flex-wrap gap-1 mb-2">
                {crop.district_suitability.map((d) => (
                  <span key={d} className="text-xs bg-[#0a1f5c] text-slate-400 px-1.5 py-0.5 rounded border border-[#1e3a8a]">
                    {d}
                  </span>
                ))}
              </div>

              {/* Stats */}
              <div className="grid grid-cols-2 gap-2 text-xs text-slate-400">
                <div>
                  <span className="text-slate-500">Water eff.</span>{' '}
                  <span className="text-slate-300">{crop.water_efficiency}/10</span>
                </div>
                <div>
                  <span className="text-slate-500">Yield</span>{' '}
                  <span className="text-slate-300">{crop.yield_potential_t_ha} t/ha</span>
                </div>
              </div>

              {crop.notes && (
                <p className="text-xs text-slate-500 mt-2 line-clamp-2">{crop.notes}</p>
              )}
            </div>
          ))}
        </div>
      )}

      <p className="text-xs text-slate-600 italic">{t('disclaimer')}</p>
    </div>
  )
}
