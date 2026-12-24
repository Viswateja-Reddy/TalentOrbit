import api from './api.js'

export async function getReadinessOptions() {
  const { data } = await api.get('/readiness/options')
  return data
}

export async function getReadinessOverview(params = {}) {
  const { data } = await api.get('/readiness/overview', { params })
  return data
}

export async function calculateReadiness(params = {}) {
  const { data } = await api.post('/readiness/calculate', null, { params })
  return data
}

export async function getReadinessHistory(params = {}) {
  const { data } = await api.get('/readiness/history', { params })
  return data
}

export async function getReadinessHistoryDetail(snapshotId) {
  const { data } = await api.get(`/readiness/history/${snapshotId}`)
  return data
}

export async function compareReadinessSnapshots(snapshotAId, snapshotBId) {
  const { data } = await api.post('/readiness/history/compare', {
    snapshot_a_id: snapshotAId,
    snapshot_b_id: snapshotBId,
  })
  return data
}

export async function getCareerPaths() {
  const { data } = await api.get('/readiness/career-paths')
  return data
}

export async function analyzeCareerTransition(currentRoleId, targetRoleId, weeklyHours = 10) {
  const { data } = await api.post('/readiness/career-paths/transition', {
    current_role_id: currentRoleId,
    target_role_id: targetRoleId,
    weekly_hours: weeklyHours,
  })
  return data
}

export async function getTransitionAdvisor(currentRoleId, targetRoleId, weeklyHours = 10, aiConsent = false) {
  const { data } = await api.post('/readiness/career-paths/transition/advisor', {
    current_role_id: currentRoleId,
    target_role_id: targetRoleId,
    weekly_hours: weeklyHours,
    ai_consent: aiConsent,
  })
  return data
}

export async function getReadinessInsights(params = {}) {
  const { data } = await api.get('/readiness/insights', { params })
  return data
}

export async function generateReadinessInsights(payload = {}) {
  const { data } = await api.post('/readiness/insights/generate', payload)
  return data
}

export async function downloadReadinessReport(format = 'pdf', params = {}) {
  const response = await api.get('/readiness/report/export', {
    params: { format, ...params },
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
  const disposition = response.headers?.['content-disposition'] || ''
  const match = disposition.match(/filename="?([^";]+)"?/)
  link.download = match ? match[1] : `TalentOrbit_Readiness_Report.${format}`
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.URL.revokeObjectURL(url)
}

export async function getScenarioOptions() {
  const { data } = await api.get('/scenarios/options')
  return data
}

export async function previewScenario(payload) {
  const { data } = await api.post('/scenarios/preview', payload)
  return data
}

export async function compareStrategies(payload) {
  const { data } = await api.post('/scenarios/strategies/compare', payload)
  return data
}

export async function listScenarios() {
  const { data } = await api.get('/scenarios')
  return data
}

export async function getScenarioDetail(scenarioId) {
  const { data } = await api.get(`/scenarios/${scenarioId}`)
  return data
}

export async function saveScenario(payload) {
  const { data } = await api.post('/scenarios', payload)
  return data
}

export async function updateScenario(scenarioId, payload) {
  const { data } = await api.patch(`/scenarios/${scenarioId}`, payload)
  return data
}

export async function duplicateScenario(scenarioId) {
  const { data } = await api.post(`/scenarios/${scenarioId}/duplicate`)
  return data
}

export async function deleteScenario(scenarioId) {
  const { data } = await api.delete(`/scenarios/${scenarioId}`)
  return data
}

export async function compareSavedScenarios(scenarioIds) {
  const { data } = await api.post('/scenarios/compare', { scenario_ids: scenarioIds })
  return data
}

export async function rebaseScenarioPreview(scenarioId) {
  const { data } = await api.post(`/scenarios/${scenarioId}/rebase-preview`)
  return data
}

export async function rebaseScenarioConfirm(scenarioId) {
  const { data } = await api.post(`/scenarios/${scenarioId}/rebase`)
  return data
}

export async function getProjectionVsActual(scenarioId) {
  const { data } = await api.get(`/scenarios/${scenarioId}/projection-vs-actual`)
  return data
}

export async function getScenarioRoadmapPreview(scenarioId) {
  const { data } = await api.post(`/scenarios/${scenarioId}/roadmap-preview`)
  return data
}

export async function downloadScenarioExport(scenarioId, format = 'json') {
  const response = await api.get(`/scenarios/${scenarioId}/export`, {
    params: { format },
    responseType: 'blob',
  })
  const blob = new Blob([response.data])
  const url = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  const disposition = response.headers?.['content-disposition'] || ''
  const match = disposition.match(/filename="?([^";]+)"?/)
  link.download = match ? match[1] : `scenario.${format}`
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.URL.revokeObjectURL(url)
}
