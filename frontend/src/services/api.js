import axios from 'axios'
import {
  getAccessToken,
  getRefreshToken,
  getSessionEpoch,
  notifySessionExpired,
  rotateTokensIfEpochMatches,
} from './tokenStore.js'

const rawBaseUrl = import.meta.env.VITE_API_BASE_URL || ''
export const API_BASE_URL = rawBaseUrl.replace(/\/+$/, '')

const PUBLIC_AUTH_PATHS = ['/auth/login', '/auth/register', '/auth/refresh']

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    Accept: 'application/json',
    'Content-Type': 'application/json',
  },
})

// Dedicated refresh client with no auth/retry interceptors to prevent recursion
const refreshClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    Accept: 'application/json',
    'Content-Type': 'application/json',
  },
})

let refreshPromise = null

export function formatApiError(error) {
  if (error?.response) {
    const status = error.response.status
    const detail = error.response.data?.detail
    if (typeof detail === 'string' && detail.trim()) {
      return detail.trim()
    }
    if (Array.isArray(detail) && detail[0]?.msg) {
      return String(detail[0].msg).replace(/^Value error,\s*/i, '').trim()
    }
    if (status === 429) {
      return 'Too many requests. Please wait a moment and try again.'
    }
    if (status === 503) {
      return 'The backend service is temporarily unavailable.'
    }
    return `Server responded with HTTP ${status}.`
  }

  if (error?.code === 'ECONNABORTED') {
    return 'Request timed out while waiting for the backend server.'
  }

  if (error?.request) {
    return 'Unable to reach the backend server. Confirm FastAPI is running on the configured URL.'
  }

  return error?.message || 'An unexpected network error occurred.'
}

function normalizeError(error) {
  const normalized = new Error(formatApiError(error))
  normalized.cause = error
  normalized.status = error?.response?.status ?? null
  normalized.response = error?.response
  return normalized
}

function isTrustedBackendRequest(config) {
  const url = String(config?.url || '')
  if (!url) return false
  if (url.startsWith('/')) return true
  if (!API_BASE_URL) return false
  return url.startsWith(API_BASE_URL)
}

function isPublicAuthPath(config) {
  const url = String(config?.url || '')
  return PUBLIC_AUTH_PATHS.some((path) => url === path || url.endsWith(path))
}

async function performSingleFlightRefresh(expectedEpoch) {
  if (refreshPromise) {
    return refreshPromise
  }

  const currentRefreshToken = getRefreshToken()
  if (!currentRefreshToken) {
    notifySessionExpired()
    return null
  }

  refreshPromise = refreshClient
    .post('/auth/refresh', { refresh_token: currentRefreshToken })
    .then((response) => {
      const data = response?.data
      if (!data?.access_token || !data?.refresh_token) {
        notifySessionExpired()
        return null
      }
      const applied = rotateTokensIfEpochMatches(
        expectedEpoch,
        data.access_token,
        data.refresh_token,
      )
      return applied ? data.access_token : null
    })
    .catch((err) => {
      const status = err?.response?.status
      // Only expire the session on auth rejection (401/403), not transient network failure
      if (status === 401 || status === 403) {
        if (getSessionEpoch() === expectedEpoch) {
          notifySessionExpired()
        }
      }
      throw normalizeError(err)
    })
    .finally(() => {
      refreshPromise = null
    })

  return refreshPromise
}

api.interceptors.request.use((config) => {
  if (isTrustedBackendRequest(config) && !isPublicAuthPath(config)) {
    const token = getAccessToken()
    if (token) {
      config.headers = config.headers || {}
      config.headers.Authorization = `Bearer ${token}`
      config._authTokenUsed = token
      config._authEpochUsed = getSessionEpoch()
    }
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const status = error?.response?.status
    const originalRequest = error?.config

    const canAttemptRefresh =
      status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      isTrustedBackendRequest(originalRequest) &&
      !isPublicAuthPath(originalRequest) &&
      Boolean(getRefreshToken())

    if (!canAttemptRefresh) {
      return Promise.reject(normalizeError(error))
    }

    originalRequest._retry = true

    // Late 401 handling: if a newer access token already exists, retry without rotating again
    const latestToken = getAccessToken()
    if (
      latestToken &&
      originalRequest._authTokenUsed &&
      latestToken !== originalRequest._authTokenUsed
    ) {
      originalRequest.headers = originalRequest.headers || {}
      originalRequest.headers.Authorization = `Bearer ${latestToken}`
      return api(originalRequest)
    }

    const epochAtFailure = originalRequest._authEpochUsed ?? getSessionEpoch()
    try {
      const newAccessToken = await performSingleFlightRefresh(epochAtFailure)
      if (!newAccessToken) {
        return Promise.reject(normalizeError(error))
      }
      originalRequest.headers = originalRequest.headers || {}
      originalRequest.headers.Authorization = `Bearer ${newAccessToken}`
      return api(originalRequest)
    } catch (refreshError) {
      return Promise.reject(refreshError)
    }
  },
)

export default api
