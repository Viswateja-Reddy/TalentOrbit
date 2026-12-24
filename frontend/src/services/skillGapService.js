import api from './api.js'

export async function getSkillGapOptions() {
  const { data } = await api.get('/skill-gap/options')
  return data
}

export async function getSkillGapProfileSummary() {
  const { data } = await api.get('/skill-gap/profile-summary')
  return data
}

export async function runSkillGapAnalysis(payload) {
  const { data } = await api.post('/skill-gap/analyze', payload)
  return data
}

export async function getSkillGapHistory({ limit = 20, offset = 0 } = {}) {
  const { data } = await api.get('/skill-gap/history', { params: { limit, offset } })
  return data
}

export async function getLatestSkillGapAnalysis() {
  const { data } = await api.get('/skill-gap/latest')
  return data
}

export async function getSkillGapDetail(analysisId) {
  const { data } = await api.get(`/skill-gap/${analysisId}`)
  return data
}

export async function retrySkillGapRecommendations(analysisId) {
  const { data } = await api.post(`/skill-gap/${analysisId}/recommendations`)
  return data
}

export async function deleteSkillGapAnalysis(analysisId) {
  await api.delete(`/skill-gap/${analysisId}`)
}
