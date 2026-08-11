// src/components/agents/AgentStatusPanel.tsx
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { runAllAgents } from '../../api/dashboard'
import { timeAgo } from '../../utils/salinity'
import type { AgentStatus } from '../../types'

interface Props {
  statuses?: AgentStatus[]
  fieldId?: string
}

const STATUS_ICON: Record<string, string> = {
  ok:      '✅',
  error:   '❌',
  never:   '⚪',
  fallback:'🟡',
}

export default function AgentStatusPanel({ statuses, fieldId }: Props) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const [runLog, setRunLog] = useState<string | null>(null)

  const { mutate: triggerRunAll, isPending } = useMutation({
    mutationFn: runAllAgents,
    onSuccess: (data) => {
      setRunLog(`Processed ${data.fields_processed} fields`)
      // Invalidate dashboard query to force a fresh fetch
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
    },
    onError: (err: Error) => setRunLog(`Error: ${err.message}`),
  })

  const displayStatuses: AgentStatus[] = statuses ?? Array.from({ length: 5 }, (_, i) => ({
    agent_id:   i + 1,
    agent_name: t(`agents.${i + 1}`),
    last_run:   null,
    status:     'never',
  }))

  return (
    <div className="rounded-xl border border-[#1e3a8a] bg-[#0a1f5c]/50 p-4">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-slate-200">{t('agent_status')}</h3>
        <button
          onClick={() => triggerRunAll()}
          disabled={isPending}
          className="px-3 py-1.5 bg-[#0F62FE] hover:bg-blue-600 disabled:opacity-60 text-white text-xs font-semibold rounded transition-colors"
        >
          {isPending ? t('running') : t('run_agents')}
        </button>
      </div>

      <div className="space-y-2">
        {displayStatuses.map((s) => (
          <div key={s.agent_id} className="flex items-center justify-between text-sm">
            <div className="flex items-center gap-2">
              <span>{STATUS_ICON[s.status] ?? '⚪'}</span>
              <span className="text-slate-300">
                <span className="text-slate-500 text-xs">A{s.agent_id}</span>{' '}
                {s.agent_name}
              </span>
            </div>
            <span className="text-xs text-slate-500">{timeAgo(s.last_run)}</span>
          </div>
        ))}
      </div>

      {runLog && (
        <p className="mt-3 text-xs text-green-400 border-t border-[#1e3a8a] pt-2">{runLog}</p>
      )}
    </div>
  )
}
