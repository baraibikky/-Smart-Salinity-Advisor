// src/components/ui/AIAdvisoryCard.tsx
// Displays Granite LLM–generated text with appropriate badge.

interface Props {
  text: string
  isFallback?: boolean
  title?: string
}

export default function AIAdvisoryCard({ text, isFallback = false, title = 'AI Advisory' }: Props) {
  if (!text) return null

  const isFallbackText = text.startsWith('[FALLBACK]') || isFallback
  const displayText = text.replace(/^\[FALLBACK\]\s*/, '')

  return (
    <div className={`rounded-lg border p-4 ${
      isFallbackText
        ? 'border-slate-600/50 bg-slate-800/40'
        : 'border-[#0F62FE]/40 bg-[#0F62FE]/10'
    }`}>
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">{title}</span>
        <span className={`text-xs px-2 py-0.5 rounded font-medium ${
          isFallbackText
            ? 'bg-slate-600/50 text-slate-400'
            : 'bg-[#0F62FE]/30 text-blue-300'
        }`}>
          {isFallbackText ? '⚪ Fallback' : '🤖 AI-generated'}
        </span>
      </div>
      <p className="text-sm text-slate-200 leading-relaxed whitespace-pre-line">{displayText}</p>
      {!isFallbackText && (
        <p className="text-xs text-slate-500 mt-2 italic">
          IBM Granite LLM — Validate with local agricultural extension officer
        </p>
      )}
    </div>
  )
}
