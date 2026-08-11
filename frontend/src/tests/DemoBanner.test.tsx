// src/tests/DemoBanner.test.tsx
import { render, screen } from '@testing-library/react'
import { I18nextProvider } from 'react-i18next'
import i18n from '../i18n'
import DemoBanner from '../components/layout/DemoBanner'

describe('DemoBanner', () => {
  it('renders the DEMO MODE warning text', () => {
    render(
      <I18nextProvider i18n={i18n}>
        <DemoBanner />
      </I18nextProvider>
    )
    expect(screen.getByText(/DEMO MODE/i)).toBeDefined()
  })

  it('is always visible (not conditional)', () => {
    const { container } = render(
      <I18nextProvider i18n={i18n}>
        <DemoBanner />
      </I18nextProvider>
    )
    expect(container.firstChild).not.toBeNull()
  })
})
