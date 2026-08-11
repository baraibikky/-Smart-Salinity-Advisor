// src/api/crops.ts
import apiClient from './client'
import type { CropKBEntry, CropRecommendation } from '../types'

export const fetchCrops = async (params: {
  ec_min?: number
  ec_max?: number
  season?: string
  district?: string
}): Promise<{ count: number; crops: CropKBEntry[] }> => {
  const { data } = await apiClient.get('/api/crops', { params })
  return data
}

export const fetchCropRecommendation = async (
  fieldId: string
): Promise<{ field_id: string; crop_recommendation: CropRecommendation }> => {
  const { data } = await apiClient.get(`/api/crops/recommend/${fieldId}`)
  return data
}

export const fetchIrrigationPlan = async (fieldId: string) => {
  const { data } = await apiClient.get(`/api/irrigation/${fieldId}`)
  return data
}

export const fetchFields = async (district?: string) => {
  const { data } = await apiClient.get('/api/fields', {
    params: district ? { district } : {},
  })
  // Backend returns a bare array; normalise to { fields: [...] } for consumers
  const fields = Array.isArray(data) ? data : (data.fields ?? [])
  return { fields }
}

export const fetchField = async (fieldId: string) => {
  const { data } = await apiClient.get(`/api/fields/${fieldId}`)
  return data
}
