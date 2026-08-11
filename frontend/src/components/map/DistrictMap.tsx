// src/components/map/DistrictMap.tsx
// Leaflet map with 9 field polygon overlays colour-coded by salinity class.
import { MapContainer, TileLayer, GeoJSON, Tooltip, useMap } from 'react-leaflet'
import type { Layer, LeafletMouseEvent } from 'leaflet'
// @ts-ignore - CSS import resolved by Vite bundler
import 'leaflet/dist/leaflet.css'
import type { FieldDashboardEntry } from '../../types'
import { salinityColour, alertIcon, formatEC } from '../../utils/salinity'

interface Props {
  fields: FieldDashboardEntry[]
  onFieldClick: (fieldId: string) => void
  selectedFieldId?: string | null
}

// Gujarat centre
const GUJARAT_CENTER: [number, number] = [22.3, 70.5]

function MapBounds({ fields }: { fields: FieldDashboardEntry[] }) {
  const map = useMap()
  if (fields.length > 0) {
    map.setView(GUJARAT_CENTER, 7)
  }
  return null
}

export default function DistrictMap({ fields, onFieldClick, selectedFieldId }: Props) {
  const validFields = fields.filter(
    (f) => f.geojson_feature?.geometry && f.geojson_feature.geometry.coordinates?.length > 0
  )

  return (
    <div className="rounded-xl overflow-hidden border border-[#1e3a8a] h-[380px]">
      <MapContainer
        center={GUJARAT_CENTER}
        zoom={7}
        className="h-full w-full"
        scrollWheelZoom
      >
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://openstreetmap.org">OpenStreetMap</a>'
        />
        <MapBounds fields={validFields} />

        {validFields.map((field) => {
          const colour  = salinityColour(field.salinity_class)
          const isSelected = field.field_id === selectedFieldId
          return (
            <GeoJSON
              key={field.field_id}
              data={field.geojson_feature.geometry as GeoJSON.Geometry}
              style={{
                color:       isSelected ? '#ffffff' : colour,
                fillColor:   colour,
                fillOpacity: isSelected ? 0.8 : 0.55,
                weight:      isSelected ? 3 : 1.5,
              }}
              eventHandlers={{
                click: (_e: LeafletMouseEvent) => onFieldClick(field.field_id),
                mouseover: (e: LeafletMouseEvent) => {
                  (e.target as Layer & { setStyle: (s: object) => void }).setStyle({ fillOpacity: 0.75 })
                },
                mouseout: (e: LeafletMouseEvent) => {
                  (e.target as Layer & { setStyle: (s: object) => void }).setStyle({
                    fillOpacity: isSelected ? 0.8 : 0.55,
                  })
                },
              }}
            >
              <Tooltip sticky>
                <div className="text-xs">
                  <div className="font-semibold">{field.field_name}</div>
                  <div>{field.district} · {formatEC(field.ec_value)}</div>
                  <div>{alertIcon(field.alert_level)} {field.salinity_class}</div>
                </div>
              </Tooltip>
            </GeoJSON>
          )
        })}
      </MapContainer>
    </div>
  )
}
