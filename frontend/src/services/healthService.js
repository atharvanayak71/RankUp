import apiClient from './apiClient'

export async function fetchAppHealth() {
  const response = await apiClient.get('/health')
  return response.data
}

export async function fetchDbHealth() {
  const response = await apiClient.get('/health/db')
  return response.data
}
