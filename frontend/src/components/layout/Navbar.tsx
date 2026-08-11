// src/components/layout/Navbar.tsx
import { Link, useLocation } from 'react-router-dom'
import { useTranslation } from 'react-i18next'

const NAV_LINKS = [
  { to: '/',           key: 'nav_dashboard'   },
  { to: '/alerts',     key: 'nav_alerts'      },
  { to: '/crops',      key: 'nav_crops'       },
  { to: '/reclamation',key: 'nav_reclamation' },
  { to: '/settings',   key: 'nav_settings'    },
] as const

export default function Navbar() {
  const { t } = useTranslation()
  const { pathname } = useLocation()

  return (
    <nav className="flex items-center justify-between px-6 py-3 border-b border-[#1e3a8a] bg-[#0a1f5c]">
      {/* Brand */}
      <Link to="/" className="flex items-center gap-2 text-white font-semibold text-lg">
        <span className="text-2xl">🌊</span>
        <span className="hidden sm:inline">{t('app_title')}</span>
        <span className="sm:hidden">SSA</span>
      </Link>

      {/* Nav links */}
      <div className="flex items-center gap-1">
        {NAV_LINKS.map(({ to, key }) => (
          <Link
            key={to}
            to={to}
            className={`px-3 py-1.5 rounded text-sm font-medium transition-colors ${
              pathname === to
                ? 'bg-[#0F62FE] text-white'
                : 'text-slate-300 hover:text-white hover:bg-white/10'
            }`}
          >
            {t(key)}
          </Link>
        ))}
      </div>
    </nav>
  )
}
