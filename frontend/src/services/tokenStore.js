/**
 * Pure in-memory token store for Phase 4.
 * Tokens are NEVER persisted to localStorage, sessionStorage, or IndexedDB.
 * A monotonically increasing sessionEpoch ensures late refresh responses
 * cannot restore a session after logout or overwrite a different user's session.
 */

let accessToken = null
let refreshToken = null
let sessionEpoch = 0
let onSessionExpiredCallback = null

export function setTokens(nextAccessToken, nextRefreshToken) {
  accessToken = nextAccessToken || null
  refreshToken = nextRefreshToken || null
  sessionEpoch += 1
}

export function rotateTokensIfEpochMatches(expectedEpoch, nextAccessToken, nextRefreshToken) {
  if (expectedEpoch !== sessionEpoch) {
    return false
  }
  accessToken = nextAccessToken || null
  refreshToken = nextRefreshToken || null
  sessionEpoch += 1
  return true
}

export function clearTokens() {
  accessToken = null
  refreshToken = null
  sessionEpoch += 1
}

export function getAccessToken() {
  return accessToken
}

export function getRefreshToken() {
  return refreshToken
}

export function getSessionEpoch() {
  return sessionEpoch
}

export function hasTokens() {
  return Boolean(accessToken && refreshToken)
}

export function setOnSessionExpired(callback) {
  onSessionExpiredCallback = typeof callback === 'function' ? callback : null
}

export function notifySessionExpired() {
  clearTokens()
  if (onSessionExpiredCallback) {
    onSessionExpiredCallback()
  }
}
