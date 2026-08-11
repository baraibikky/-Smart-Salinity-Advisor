// src/api/dashboard.ts
import apiClient from './client'
import type {
  DashboardPayload,
  FieldDashboardEntry,
  AgentRunRequest,
  AgentRunResponse,
  AlertsListResponse,
  SensorReadingsResponse,
  HealthResponse,
} from '../types'

export const fetchDashboard = async (
  district?: string,
  refresh = false
): Promise<DashboardPayload> => {
  const params: Record<string, string | boolean> = {}
  if (district) params.district = district
  if (refresh)  params.refresh  = true
  const { data } = await apiClient.get<DashboardPayload>('/api/dashboard', { params })
  return data
}

export const fetchFieldEntry = async (
  fieldId: string
): Promise<{ field_id: string; dashboard_entry: FieldDashboardEntry }> => {
  const { data } = await apiClient.post<AgentRunResponse>('/api/agents/run', {
    field_id: fieldId,
    trigger: 'field_detail',
  } satisfies AgentRunRequest)
  return { field_id: fieldId, dashboard_entry: data.dashboard_entry }
}

export const runAgents = async (
  fieldId: string
): Promise<AgentRunResponse> => {
  const { data } = await apiClient.post<AgentRunResponse>('/api/agents/run', {
    field_id: fieldId,
    trigger: 'manual',
  })
  return data
}

export const runAllAgents = async (): Promise<{
  fields_processed: number
  results: Array<{
    field_id: string
    field_name: string
    district: string
    health_score: number | null
    salinity_class: string | null
    alert_level: string | null
    duration_seconds: number | null
  }>
}> => {
  const { data } = await apiClient.post('/api/agents/run-all')
  return data
}

export const fetchAlerts = async (
  level?: string,
  fieldId?: string
): Promise<AlertsListResponse> => {
  const params: Record<string, string> = {}
  if (level)   params.level    = level
  if (fieldId) params.field_id = fieldId
  const { data } = await apiClient.get<AlertsListResponse>('/api/alerts', { params })
  return data
}

export const acknowledgeAlert = async (alertId: string) => {
  const { data } = await apiClient.post(`/api/alerts/${alertId}/ack`)
  return data
}

export const unacknowledgeAlert = async (alertId: string) => {
  const { data } = await apiClient.post(`/api/alerts/${alertId}/unack`)
  return data
}

export const fetchSensorReadings = async (
  fieldId: string,
  days = 7
): Promise<SensorReadingsResponse> => {
  const { data } = await apiClient.get<SensorReadingsResponse>(
    `/api/sensor-readings/${fieldId}`,
    { params: { days } }
  )
  return data
}

export const fetchHealth = async (): Promise<HealthResponse> => {
  const { data } = await apiClient.get<HealthResponse>('/api/health')
  return data
}

export const invalidateCache = async (fieldId?: string) => {
  const params = fieldId ? { field_id: fieldId } : {}
  const { data } = await apiClient.post('/api/agents/cache/invalidate', null, { params })
  return data
}
