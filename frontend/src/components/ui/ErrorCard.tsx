// src/components/ui/ErrorCard.tsx
interface Props {
  message: string
  onRetry?: () => void
}
export default function ErrorCard({ message, onRetry }: Props) {
  return (
    <div className="rounded-lg border border-red-500/40 bg-red-500/10 p-4 text-red-300 text-sm flex items-start gap-3">
      <span className="text-lg">⚠️</span>
      <div className="flex-1">
        <p className="font-medium">Error</p>
        <p className="text-red-400 mt-0.5">{message}</p>
        {onRetry && (
          <button
            onClick={onRetry}
            className="mt-2 px-3 py-1 bg-red-500/20 hover:bg-red-500/30 rounded text-red-300 text-xs font-medium transition-colors"
          >
            Retry
          </button>
        )}
      </div>
    </div>
  )
}
