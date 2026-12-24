import api from './api.js'

export async function getTwinOverview() {
  const { data } = await api.get('/career-twin/overview')
  return data
}

export async function refreshCareerTwin() {
  const { data } = await api.post('/career-twin/refresh')
  return data
}

export async function getTwinSkills(params = {}) {
  const { data } = await api.get('/career-twin/skills', { params })
  return data
}

export async function getTwinSkillDetail(skillId) {
  const { data } = await api.get(`/career-twin/skills/${skillId}`)
  return data
}

export async function getTwinEvidence(params = {}) {
  const { data } = await api.get('/career-twin/evidence', { params })
  return data
}

export async function getTwinAnalytics(params = {}) {
  const { data } = await api.get('/career-twin/analytics', { params })
  return data
}

export async function getTwinTimeline(params = {}) {
  const { data } = await api.get('/career-twin/timeline', { params })
  return data
}

export async function getTwinSnapshots() {
  const { data } = await api.get('/career-twin/snapshots')
  return data
}

export async function createTwinSnapshot() {
  const { data } = await api.post('/career-twin/snapshots')
  return data
}

export async function compareTwinSnapshots(snapshotIdA, snapshotIdB) {
  const { data } = await api.post('/career-twin/compare', {
    snapshot_id_a: snapshotIdA,
    snapshot_id_b: snapshotIdB,
  })
  return data
}

export async function getTwinInsights() {
  const { data } = await api.get('/career-twin/insights')
  return data
}

export async function generateTwinInsights(payload) {
  const { data } = await api.post('/career-twin/insights/generate', payload)
  return data
}

export async function previewSkillSplit(userSkillId) {
  const { data } = await api.post('/career-twin/skills/split-preview', { user_skill_id: userSkillId })
  return data
}

export async function exportTwinCsv() {
  const { data } = await api.get('/career-twin/export/csv', { responseType: 'text' })
  return data
}

export async function exportTwinJson() {
  const { data } = await api.get('/career-twin/export/json')
  return data
}
