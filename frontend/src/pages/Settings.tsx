// src/pages/Settings.tsx
// Language switcher, demo data info, and system health check.
import { useTranslation } from 'react-i18next'
import { useQuery } from '@tanstack/react-query'
import { fetchHealth } from '../api/dashboard'

const LANGUAGES = [
  { code: 'en', label: 'English', native: 'English' },
  { code: 'gu', label: 'Gujarati', native: 'ગુજરાતી' },
  { code: 'hi', label: 'Hindi', native: 'हिन्दी' },
] as const

export default function Settings() {
  const { t, i18n } = useTranslation()

  const { data: health, isLoading } = useQuery({
    queryKey: ['health'],
    queryFn:  fetchHealth,
    staleTime: 60_000,
  })

  const changeLanguage = (code: string) => {
    i18n.changeLanguage(code)
    localStorage.setItem('ssa_lang', code)
  }

  return (
    <div className="space-y-6 max-w-xl">
      {/* Header */}
      <div>
        <h1 className="text-xl font-semibold text-white">{t('nav_settings')}</h1>
        <p className="text-sm text-slate-400">Application preferences and system information</p>
      </div>

      {/* Language selector */}
      <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/40 p-5">
        <h2 className="text-sm font-semibold text-slate-200 mb-4">🌐 {t('language')}</h2>
        <div className="grid grid-cols-3 gap-3">
          {LANGUAGES.map(({ code, label, native }) => (
            <button
              key={code}
              onClick={() => changeLanguage(code)}
              className={`rounded-lg border p-3 text-center transition-colors ${
                i18n.language === code
                  ? 'border-[#0F62FE] bg-[#0F62FE]/20 text-white'
                  : 'border-[#1e3a8a] bg-[#061235] text-slate-400 hover:border-[#0F62FE]/50 hover:text-white'
              }`}
            >
              <p className="font-medium text-sm">{native}</p>
              <p className="text-xs text-slate-500 mt-0.5">{label}</p>
              {i18n.language === code && (
                <p className="text-xs text-[#0F62FE] mt-1">✓ Active</p>
              )}
            </button>
          ))}
        </div>
        <p className="text-xs text-slate-500 mt-3">
          Alert messages will be displayed in the selected language.
          Farmer SMS/WhatsApp alerts are always sent in all 3 languages.
        </p>
      </div>

      {/* Demo data info */}
      <div className="rounded-xl border border-yellow-500/30 bg-yellow-500/8 p-5">
        <h2 className="text-sm font-semibold text-yellow-300 mb-3">⚠️ Demo Mode</h2>
        <p className="text-sm text-slate-300 leading-relaxed">
          This application is running in <strong className="text-yellow-300">DEMO MODE</strong>.
          All sensor readings are mathematically simulated to demonstrate the full system capability.
          No real IoT sensors are connected.
        </p>
        <div className="mt-3 space-y-1 text-xs text-slate-400">
          <p>• 9 virtual fields across Bhavnagar, Jamnagar, and Kutch districts</p>
          <p>• 90 days of simulated sensor history (RNG seed=42)</p>
          <p>• EC values, pH, TDS, temperature are procedurally generated</p>
          <p>• AI advisories from IBM Granite LLM (may show fallback in offline mode)</p>
        </div>
        <p className="text-xs text-slate-500 mt-3 italic">
          To connect real sensors, replace <code className="text-slate-400">backend/data/demo_sensor_data.py</code> with your IoT integration.
        </p>
      </div>

      {/* System health */}
      <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/40 p-5">
        <h2 className="text-sm font-semibold text-slate-200 mb-3">🖥 System Health</h2>
        {isLoading ? (
          <p className="text-slate-500 text-sm">Checking…</p>
        ) : health ? (
          <div className="space-y-2">
            {[
              { label: 'API Status',    value: health.status,    ok: health.status === 'ok' },
              { label: 'Demo Mode',     value: health.demo_mode ? 'Enabled' : 'Disabled', ok: health.demo_mode },
              { label: 'IBM watsonx.ai',value: health.ibm_configured ? 'Configured' : 'Not configured', ok: health.ibm_configured },
              { label: 'IBM Cloudant',  value: health.cloudant_available ? 'Connected' : 'In-memory fallback', ok: health.cloudant_available },
            ].map(({ label, value, ok }) => (
              <div key={label} className="flex items-center justify-between text-sm py-1.5 border-b border-[#1e3a8a]/40 last:border-0">
                <span className="text-slate-400">{label}</span>
                <span className={`font-medium flex items-center gap-1.5 ${ok ? 'text-green-400' : 'text-yellow-400'}`}>
                  <span>{ok ? '●' : '○'}</span>
                  {String(value)}
                </span>
              </div>
            ))}
            <p className="text-xs text-slate-500 mt-2">Version: {health.version}</p>
          </div>
        ) : (
          <p className="text-slate-500 text-sm">Unable to reach backend API</p>
        )}
      </div>

      {/* About */}
      <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/40 p-5">
        <h2 className="text-sm font-semibold text-slate-200 mb-3">ℹ️ About</h2>
        <div className="space-y-1 text-xs text-slate-400">
          <p><strong className="text-slate-300">Smart Salinity Advisor</strong> — Gujarat Hackathon 2026, Challenge 1</p>
          <p>Monitors soil/groundwater salinity in Gujarat coastal districts</p>
          <p>Powered by 5 IBM Granite LLM agents via watsonx.ai</p>
          <p className="pt-2 text-slate-500">
            Backend: Python 3.11 + FastAPI · Frontend: React 18 + Vite + TypeScript
          </p>
          <p className="text-slate-500">IBM Cloudant · IBM Cloud Code Engine</p>
        </div>
      </div>
    </div>
  )
}
