// src/pages/AlertCenter.tsx
// Alert feed with level filter, acknowledge button, and per-language messages.
import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { fetchAlerts, acknowledgeAlert, unacknowledgeAlert } from '../api/dashboard'
import AlertBadge from '../components/ui/AlertBadge'
import LoadingSpinner from '../components/ui/LoadingSpinner'
import ErrorCard from '../components/ui/ErrorCard'
import { timeAgo } from '../utils/salinity'
import type { AlertLevel, AlertsListResponse } from '../types'

const LEVELS: Array<AlertLevel | 'ALL'> = ['ALL', 'CRITICAL', 'WARNING', 'INFO']

export default function AlertCenter() {
  const { t, i18n } = useTranslation()
  const queryClient = useQueryClient()
  const [level, setLevel]         = useState<AlertLevel | 'ALL'>('ALL')
  const [showAcked, setShowAcked] = useState(false)
  // Track recently-acked IDs so the card stays visible briefly with success state
  const [justAcked, setJustAcked] = useState<Set<string>>(new Set())
  // Toast message shown after successful ack
  const [toast, setToast]         = useState<string | null>(null)

  // Auto-dismiss toast after 3 s
  useEffect(() => {
    if (!toast) return
    const t = setTimeout(() => setToast(null), 3000)
    return () => clearTimeout(t)
  }, [toast])

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ['alerts', level],
    queryFn:  () => fetchAlerts(level === 'ALL' ? undefined : level),
    staleTime: 30_000,
  })

  const { mutate: ack, isPending: isAckPending, variables: ackingId } = useMutation({
    mutationFn: acknowledgeAlert,
    onSuccess: (_result, alertId) => {
      setJustAcked((prev) => new Set(prev).add(alertId))
      setToast('Alert acknowledged ✓')
      queryClient.setQueriesData<AlertsListResponse>(
        { queryKey: ['alerts'] },
        (old) => {
          if (!old) return old
          return {
            ...old,
            alerts: old.alerts.map((a) =>
              a._id === alertId
                ? { ...a, ack_timestamp: new Date().toISOString(), notified: true }
                : a
            ),
          }
        }
      )
      setTimeout(() => {
        setJustAcked((prev) => { const n = new Set(prev); n.delete(alertId); return n })
        queryClient.invalidateQueries({ queryKey: ['alerts'] })
      }, 1500)
    },
    onError: () => setToast('Failed to acknowledge — please try again'),
  })

  const { mutate: unack, isPending: isUnackPending, variables: unackingId } = useMutation({
    mutationFn: unacknowledgeAlert,
    onSuccess: (_result, alertId) => {
      setToast('Alert reopened — marked as pending ↩')
      // Optimistically clear ack_timestamp in cache
      queryClient.setQueriesData<AlertsListResponse>(
        { queryKey: ['alerts'] },
        (old) => {
          if (!old) return old
          return {
            ...old,
            alerts: old.alerts.map((a) =>
              a._id === alertId
                ? { ...a, ack_timestamp: null, notified: false }
                : a
            ),
          }
        }
      )
      queryClient.invalidateQueries({ queryKey: ['alerts'] })
    },
    onError: () => setToast('Failed to reopen alert — please try again'),
  })

  if (isLoading) return <LoadingSpinner label="Loading alerts..." />
  if (isError)   return <ErrorCard message={(error as Error).message} onRetry={() => refetch()} />

  const alerts = data?.alerts ?? []
  // Exclude suppressed stubs and no-alert placeholder records
  const meaningful = alerts.filter((a) => a.alert_level !== null && !a.suppressed)
  // Visible = unacked + anything in justAcked (so recently acked cards stay briefly)
  const visible = showAcked
    ? meaningful
    : meaningful.filter((a) => !a.ack_timestamp || justAcked.has(a._id))

  const ackedCount   = meaningful.filter((a) => !!a.ack_timestamp).length
  const pendingCount = meaningful.filter((a) => !a.ack_timestamp).length

  // Pick message language matching UI language
  const msgKey = (a: typeof alerts[0]): string => {
    if (i18n.language === 'gu') return a.message_gu || a.message_en
    if (i18n.language === 'hi') return a.message_hi || a.message_en
    return a.message_en
  }

  return (
    <div className="space-y-5">

      {/* Toast notification */}
      {toast && (
        <div className={`fixed top-4 right-4 z-50 px-4 py-3 rounded-lg shadow-lg text-sm font-medium transition-all ${
          toast.startsWith('Failed')
            ? 'bg-red-500/90 text-white'
            : 'bg-green-500/90 text-white'
        }`}>
          {toast}
        </div>
      )}

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-white">{t('all_alerts')}</h1>
          <p className="text-sm text-slate-400">
            {pendingCount} pending · {ackedCount} acknowledged · {meaningful.length} total
          </p>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          {/* Level filter buttons */}
          {LEVELS.map((l) => (
            <button
              key={l}
              onClick={() => setLevel(l)}
              className={`px-3 py-1.5 rounded text-xs font-semibold transition-colors ${
                level === l
                  ? l === 'CRITICAL' ? 'bg-red-500/40 text-red-200'
                  : l === 'WARNING'  ? 'bg-yellow-500/40 text-yellow-200'
                  : l === 'INFO'     ? 'bg-blue-500/40 text-blue-200'
                  : 'bg-[#0F62FE] text-white'
                  : 'bg-[#0a1f5c] text-slate-400 hover:bg-[#1e3a8a]'
              }`}
            >
              {l}
            </button>
          ))}

          {/* Show/Hide acknowledged toggle — only show if there are acked alerts */}
          {ackedCount > 0 && (
            <button
              onClick={() => setShowAcked((v) => !v)}
              className={`px-3 py-1.5 rounded text-xs font-medium transition-colors border ${
                showAcked
                  ? 'border-green-500/40 bg-green-500/10 text-green-300'
                  : 'border-[#1e3a8a] bg-[#0a1f5c] text-slate-400 hover:bg-[#1e3a8a]'
              }`}
            >
              {showAcked ? `Hide Acknowledged (${ackedCount})` : `Show Acknowledged (${ackedCount})`}
            </button>
          )}
        </div>
      </div>

      {/* Empty state */}
      {visible.length === 0 ? (
        <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/40 p-12 text-center">
          <p className="text-4xl mb-3">✅</p>
          <p className="text-slate-300 font-medium">
            {pendingCount === 0 && ackedCount > 0
              ? 'All alerts acknowledged'
              : t('no_alerts')}
          </p>
          <p className="text-slate-500 text-sm mt-1">
            {level !== 'ALL'
              ? `No ${level} alerts`
              : pendingCount === 0 && ackedCount > 0
              ? `${ackedCount} acknowledged alert${ackedCount > 1 ? 's' : ''} — click "Show Acknowledged" to review`
              : 'All clear across all monitored fields'}
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {visible.map((alert) => {
            const isAcked   = !!alert.ack_timestamp
            const isAcking  = isAckPending && ackingId === alert._id
            const wasJustAcked = justAcked.has(alert._id)

            return (
              <div
                key={alert._id}
                className={`rounded-xl border p-4 transition-all duration-500 ${
                  wasJustAcked
                    ? 'border-green-500/40 bg-green-500/10 opacity-80'
                    : isAcked
                    ? 'opacity-40 border-slate-600/40 bg-slate-700/20'
                    : alert.alert_level === 'CRITICAL' ? 'border-red-500/40 bg-red-500/8'
                    : alert.alert_level === 'WARNING'  ? 'border-yellow-500/40 bg-yellow-500/8'
                    : 'border-blue-500/40 bg-blue-500/8'
                }`}
              >
                {/* Top row */}
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-2 flex-wrap">
                    <AlertBadge level={alert.alert_level} />
                    <span className="text-xs text-slate-500 font-mono">{alert.field_id}</span>
                    <span className="text-xs text-slate-500">{alert.trigger}</span>

                    {/* Just-acked success chip */}
                    {wasJustAcked && (
                      <span className="text-xs bg-green-500/30 text-green-300 px-2 py-0.5 rounded font-semibold animate-pulse">
                        ✓ Acknowledged
                      </span>
                    )}
                    {/* Previously acked chip */}
                    {isAcked && !wasJustAcked && (
                      <span className="text-xs bg-slate-600/40 text-slate-400 px-2 py-0.5 rounded">
                        ✓ {t('acknowledged')}
                      </span>
                    )}
                  </div>
                  <span className="text-xs text-slate-500 shrink-0">{timeAgo(alert.timestamp)}</span>
                </div>

                {/* Primary message */}
                <p className="mt-2 text-sm text-slate-200 leading-relaxed">{msgKey(alert)}</p>

                {/* Tri-language preview */}
                <div className="mt-3 grid grid-cols-3 gap-2">
                  {[
                    { code: 'EN', msg: alert.message_en },
                    { code: 'GU', msg: alert.message_gu },
                    { code: 'HI', msg: alert.message_hi },
                  ].map(({ code, msg }) => (
                    <div key={code} className="rounded bg-[#0a1f5c]/60 p-2">
                      <p className="text-xs text-slate-500 mb-0.5">{code}</p>
                      <p className="text-xs text-slate-300 line-clamp-2">{msg}</p>
                    </div>
                  ))}
                </div>

                {/* Acknowledge button — only on unacked, non-transitioning alerts */}
                {!isAcked && !wasJustAcked && alert.alert_level && (
                  <div className="mt-3 pt-3 border-t border-[#1e3a8a]/50 flex items-center justify-between">
                    <p className="text-xs text-slate-500">
                      {alert.alert_level === 'CRITICAL'
                        ? '⚠️ Immediate action required — acknowledge once reviewed'
                        : alert.alert_level === 'WARNING'
                        ? 'Review and acknowledge once you have noted this alert'
                        : 'Acknowledge to mark as reviewed'}
                    </p>
                    <button
                      onClick={() => ack(alert._id)}
                      disabled={isAcking || isAckPending}
                      className={`ml-3 shrink-0 px-4 py-1.5 rounded text-xs font-semibold transition-colors disabled:opacity-50 ${
                        alert.alert_level === 'CRITICAL'
                          ? 'bg-red-500/20 hover:bg-red-500/40 text-red-300 border border-red-500/40'
                          : alert.alert_level === 'WARNING'
                          ? 'bg-yellow-500/20 hover:bg-yellow-500/40 text-yellow-300 border border-yellow-500/40'
                          : 'bg-blue-500/20 hover:bg-blue-500/40 text-blue-300 border border-blue-500/40'
                      }`}
                    >
                      {isAcking ? '…' : t('acknowledge')}
                    </button>
                  </div>
                )}

                {/* Just-acked success footer */}
                {wasJustAcked && (
                  <div className="mt-3 pt-3 border-t border-green-500/20 text-xs text-green-400">
                    ✓ Alert acknowledged — this card will be removed shortly
                  </div>
                )}

                {/* Reopen button — only on already-acked cards (shown when showAcked=true) */}
                {isAcked && !wasJustAcked && (
                  <div className="mt-3 pt-3 border-t border-slate-600/30 flex items-center justify-between">
                    <p className="text-xs text-slate-500">
                      Acknowledged · {timeAgo(alert.ack_timestamp)} — reopen if action is still needed
                    </p>
                    <button
                      onClick={() => unack(alert._id)}
                      disabled={isUnackPending && unackingId === alert._id}
                      className="ml-3 shrink-0 px-3 py-1.5 rounded text-xs font-medium transition-colors disabled:opacity-50 bg-slate-700/50 hover:bg-slate-600/60 text-slate-300 border border-slate-600/50"
                    >
                      {isUnackPending && unackingId === alert._id ? '…' : '↩ Reopen'}
                    </button>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
