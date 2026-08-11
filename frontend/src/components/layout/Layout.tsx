// src/components/layout/Layout.tsx
import type { ReactNode } from 'react'
import Navbar from './Navbar'
import DemoBanner from './DemoBanner'

interface Props { children: ReactNode }

export default function Layout({ children }: Props) {
  return (
    <div className="min-h-screen flex flex-col bg-[#001141] text-slate-100">
      <DemoBanner />
      <Navbar />
      <main className="flex-1 p-4 lg:p-6 max-w-[1400px] mx-auto w-full">
        {children}
      </main>
    </div>
  )
}
