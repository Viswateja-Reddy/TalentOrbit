import api, { API_BASE_URL } from './api.js'

function isValidHealthPayload(data) {
  return (
    data !== null &&
    typeof data === 'object' &&
    typeof data.status === 'string' &&
    data.status.trim().length > 0 &&
    typeof data.service === 'string' &&
    data.service.trim().length > 0 &&
    typeof data.version === 'string' &&
    data.version.trim().length > 0
  )
}

export async function checkBackendHealth(signal) {
  const response = await api.get('/health', { signal })
  const data = response?.data

  if (!isValidHealthPayload(data)) {
    throw new Error('Backend returned a malformed health check response.')
  }

  return {
    status: data.status,
    service: data.service,
    version: data.version,
    checkedAt: new Date().toISOString(),
  }
}

export function getDocsUrl() {
  return `${API_BASE_URL}/docs`
}
