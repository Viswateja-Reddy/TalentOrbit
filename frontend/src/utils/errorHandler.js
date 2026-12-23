export function extractUserErrorMessage(error, fallback = 'Something went wrong. Please try again.') {
  if (!error) return fallback

  if (typeof error === 'string') return error

  const status = error.status ?? error.response?.status
  const detail = error.response?.data?.detail

  if (typeof detail === 'string' && detail.trim()) {
    return detail.trim()
  }

  if (Array.isArray(detail) && detail.length > 0) {
    const firstMsg = detail[0]?.msg
    if (typeof firstMsg === 'string' && firstMsg.trim()) {
      return firstMsg.replace(/^Value error,\s*/i, '').trim()
    }
  }

  if (status === 429) {
    return 'Too many attempts. Please wait a moment and try again.'
  }

  if (status === 503) {
    return 'The service is temporarily unavailable. Please try again shortly.'
  }

  if (error.message && !error.message.includes('status code')) {
    return error.message
  }

  return fallback
}
