// src/api/client.ts
// Axios instance with base URL from Vite env variable.
/// <reference types="vite/client" />

import axios from 'axios'

const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export const apiClient = axios.create({
  baseURL: BASE_URL,
  timeout: 60_000,
  headers: { 'Content-Type': 'application/json' },
})

// Response interceptor — surface error messages cleanly
apiClient.interceptors.response.use(
  (res) => res,
  (err) => {
    const message =
      err.response?.data?.detail ?? err.response?.data?.message ?? err.message
    return Promise.reject(new Error(message))
  }
)

export default apiClient
