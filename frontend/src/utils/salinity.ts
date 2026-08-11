// src/utils/salinity.ts
// Pure helper functions for salinity display logic.
import type { SalinityClass, AlertLevel } from '../types'

export const SALINITY_COLOURS: Record<SalinityClass, string> = {
  'Negligible': '#22c55e',
  'Mild':       '#eab308',
  'Moderate':   '#f97316',
  'High':       '#ef4444',
  'Very High':  '#1c1917',
}

export const SALINITY_BG: Record<SalinityClass, string> = {
  'Negligible': 'bg-green-500/20 text-green-300',
  'Mild':       'bg-yellow-500/20 text-yellow-300',
  'Moderate':   'bg-orange-500/20 text-orange-300',
  'High':       'bg-red-500/20 text-red-300',
  'Very High':  'bg-stone-800/60 text-stone-300',
}

export const ALERT_COLOURS: Record<string, string> = {
  CRITICAL: 'text-red-400',
  WARNING:  'text-yellow-400',
  INFO:     'text-blue-400',
}

export const ALERT_BG: Record<string, string> = {
  CRITICAL: 'bg-red-500/20 border-red-500/50',
  WARNING:  'bg-yellow-500/20 border-yellow-500/50',
  INFO:     'bg-blue-500/20 border-blue-500/50',
}

export function salinityColour(cls: SalinityClass): string {
  return SALINITY_COLOURS[cls] ?? '#6b7280'
}

export function healthScoreColour(score: number): string {
  if (score >= 75) return 'text-green-400'
  if (score >= 50) return 'text-yellow-400'
  if (score >= 25) return 'text-orange-400'
  return 'text-red-400'
}

export function alertIcon(level: AlertLevel | null): string {
  if (level === 'CRITICAL') return '🔴'
  if (level === 'WARNING')  return '🟡'
  if (level === 'INFO')     return 'ℹ️'
  return '✅'
}

export function trendIcon(trend: string): string {
  if (trend === 'rising')  return '↑'
  if (trend === 'falling') return '↓'
  return '→'
}

export function formatCostINR(amount: number): string {
  if (amount >= 100000) {
    return `₹${(amount / 100000).toFixed(1)}L`
  }
  if (amount >= 1000) {
    return `₹${(amount / 1000).toFixed(0)}K`
  }
  return `₹${amount}`
}

export function formatEC(ec: number): string {
  return `${ec.toFixed(1)} dS/m`
}

export function timeAgo(isoString: string | null): string {
  if (!isoString) return 'Never'
  const diff = Date.now() - new Date(isoString).getTime()
  const minutes = Math.floor(diff / 60_000)
  if (minutes < 1)   return 'Just now'
  if (minutes < 60)  return `${minutes}m ago`
  const hours = Math.floor(minutes / 60)
  if (hours < 24)    return `${hours}h ago`
  return `${Math.floor(hours / 24)}d ago`
}
