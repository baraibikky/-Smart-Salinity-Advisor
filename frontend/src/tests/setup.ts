// src/tests/setup.ts
// Vitest global setup — extends matchers, mocks window.matchMedia and ResizeObserver,
// stubs Leaflet which requires DOM APIs unavailable in jsdom.
import '@testing-library/jest-dom'
import { vi } from 'vitest'

// Leaflet tries to read CSS / create canvas — stub the whole module in tests
vi.mock('leaflet', () => ({
  default: {},
  map: vi.fn(),
  tileLayer: vi.fn(),
  geoJSON: vi.fn(),
  icon: vi.fn(),
}))

vi.mock('react-leaflet', () => ({
  MapContainer:  ({ children }: { children: React.ReactNode }) => children,
  TileLayer:     () => null,
  GeoJSON:       () => null,
  Tooltip:       ({ children }: { children: React.ReactNode }) => children,
  useMap:        () => ({ setView: vi.fn(), fitBounds: vi.fn() }),
}))

// window.matchMedia is not implemented in jsdom
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: vi.fn().mockImplementation((query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
})

// ResizeObserver is not implemented in jsdom (needed by Recharts)
;(globalThis as unknown as Record<string, unknown>).ResizeObserver = vi.fn().mockImplementation(() => ({
  observe:    vi.fn(),
  unobserve:  vi.fn(),
  disconnect: vi.fn(),
}))
