import api from './api.js'

export async function getDashboardOverview(params = {}) {
  const { data } = await api.get('/dashboard/overview', { params })
  return data
}

export async function getDashboardPreferences() {
  const { data } = await api.get('/dashboard/preferences')
  return data
}

export async function saveDashboardPreferences(prefs) {
  const { data } = await api.patch('/dashboard/preferences', prefs)
  return data
}

export async function getAnalyticsProjections(params = {}) {
  const { data } = await api.get('/analytics/projections', { params })
  return data
}

export async function compareAnalyticsPeriods(payload) {
  const { data } = await api.post('/analytics/compare/periods', payload)
  return data
}

export async function getAnalyticsInsightsHistory(limit = 15) {
  const { data } = await api.get('/analytics/insights/history', { params: { limit } })
  return data
}

export async function deleteAnalyticsInsight(insightId) {
  const { data } = await api.delete(`/analytics/insights/${insightId}`)
  return data
}

export async function getRankedActions(limit = 12, state = 'active') {
  const { data } = await api.get('/analytics/actions', { params: { limit, state } })
  return data
}

export async function downloadCustomAnalyticsReport(payload = {}) {
  const response = await api.post('/analytics/reports/custom', payload, { responseType: 'blob' })
  const blob = new Blob([response.data], { type: 'application/pdf' })
  const url = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = 'TalentOrbit_Custom_Analytics.pdf'
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.URL.revokeObjectURL(url)
}

export async function getAnalyticsOptions() {
  const { data } = await api.get('/analytics/options')
  return data
}

export async function getAnalyticsOverview(params = {}) {
  const { data } = await api.get('/analytics/overview', { params })
  return data
}

export async function getAnalyticsHeatmap(days = 180) {
  const { data } = await api.get('/analytics/heatmap', { params: { days } })
  return data
}

export async function getAnalyticsTimeline(limit = 30) {
  const { data } = await api.get('/analytics/timeline', { params: { limit } })
  return data
}

export async function getCrossModuleIntelligence() {
  const { data } = await api.get('/analytics/cross-module')
  return data
}

export async function getAnalyticsInsights(params = {}) {
  const { data } = await api.get('/analytics/insights', { params })
  return data
}

export async function generateAnalyticsInsights(payload = {}) {
  const { data } = await api.post('/analytics/insights/generate', payload)
  return data
}

export async function updateActionState(actionKey, payload) {
  const { data } = await api.patch(`/analytics/actions/${encodeURIComponent(actionKey)}`, payload)
  return data
}

export async function listGoals() {
  const { data } = await api.get('/goals')
  return data
}

export async function createGoal(payload) {
  const { data } = await api.post('/goals', payload)
  return data
}

export async function updateGoal(goalId, payload) {
  const { data } = await api.patch(`/goals/${goalId}`, payload)
  return data
}

export async function deleteGoal(goalId) {
  const { data } = await api.delete(`/goals/${goalId}`)
  return data
}

export async function downloadAnalyticsReport(format = 'pdf', payload = {}) {
  const response = await api.post(`/analytics/reports/${format}`, payload, {
    responseType: 'blob',
  })
  const mime =
    format === 'pdf'
      ? 'application/pdf'
      : format === 'csv'
        ? 'text/csv;charset=utf-8'
        : 'application/json'
  const blob = new Blob([response.data], { type: mime })
  const url = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `TalentOrbit_Analytics.${format}`
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.URL.revokeObjectURL(url)
}
