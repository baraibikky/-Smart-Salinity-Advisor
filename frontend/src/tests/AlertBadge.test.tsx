// src/tests/AlertBadge.test.tsx
import { render, screen } from '@testing-library/react'
import AlertBadge from '../components/ui/AlertBadge'
import type { AlertLevel } from '../types'

describe('AlertBadge', () => {
  it('renders nothing when level is null', () => {
    const { container } = render(<AlertBadge level={null} />)
    expect(container.firstChild).toBeNull()
  })

  it.each<AlertLevel>(['CRITICAL', 'WARNING', 'INFO'])('renders %s level', (level) => {
    render(<AlertBadge level={level} />)
    // The badge renders emoji + text as separate nodes — use regex match
    expect(screen.getByText(new RegExp(level))).toBeDefined()
  })
})
