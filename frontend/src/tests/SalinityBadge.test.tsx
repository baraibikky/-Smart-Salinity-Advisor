// src/tests/SalinityBadge.test.tsx
import { render, screen } from '@testing-library/react'
import SalinityBadge from '../components/ui/SalinityBadge'
import type { SalinityClass } from '../types'

const CLASSES: SalinityClass[] = ['Negligible', 'Mild', 'Moderate', 'High', 'Very High']

describe('SalinityBadge', () => {
  it.each(CLASSES)('renders label for class %s', (cls) => {
    render(<SalinityBadge cls={cls} />)
    expect(screen.getByText(cls)).toBeDefined()
  })

  it('applies sm size class', () => {
    const { container } = render(<SalinityBadge cls="Mild" size="sm" />)
    expect(container.querySelector('.text-xs')).not.toBeNull()
  })
})
