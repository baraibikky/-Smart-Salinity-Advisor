// src/components/layout/DemoBanner.tsx
import { useTranslation } from 'react-i18next'

export default function DemoBanner() {
  const { t } = useTranslation()
  return (
    <div
      data-testid="demo-banner"
      className="w-full bg-yellow-500/20 border-b border-yellow-500/40 text-yellow-200 text-center py-2 px-4 text-sm font-medium"
    >
      {t('demo_banner')}
    </div>
  )
}
