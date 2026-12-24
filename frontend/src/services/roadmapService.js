import api from './api.js'

export async function getRoadmapOptions() {
  const { data } = await api.get('/roadmaps/options')
  return data
}

export async function previewRoadmap(payload) {
  const { data } = await api.post('/roadmaps/preview', payload)
  return data
}

export async function generateRoadmap(payload) {
  const { data } = await api.post('/roadmaps/generate', payload)
  return data
}

export async function getActiveRoadmap() {
  const { data } = await api.get('/roadmaps/active')
  return data
}

export async function listRoadmaps({ limit = 20, offset = 0 } = {}) {
  const { data } = await api.get('/roadmaps', { params: { limit, offset } })
  return data
}

export async function getRoadmapDetail(roadmapId) {
  const { data } = await api.get(`/roadmaps/${roadmapId}`)
  return data
}

export async function updateRoadmapTask(roadmapId, taskId, payload) {
  const { data } = await api.patch(`/roadmaps/${roadmapId}/tasks/${taskId}`, payload)
  return data
}

export async function previewRoadmapAdaptation(roadmapId, payload) {
  const { data } = await api.post(`/roadmaps/${roadmapId}/adapt-preview`, payload)
  return data
}

export async function applyRoadmapAdaptation(roadmapId, payload) {
  const { data } = await api.post(`/roadmaps/${roadmapId}/adapt`, payload)
  return data
}

export async function pauseRoadmap(roadmapId) {
  const { data } = await api.post(`/roadmaps/${roadmapId}/pause`)
  return data
}

export async function resumeRoadmap(roadmapId) {
  const { data } = await api.post(`/roadmaps/${roadmapId}/resume`)
  return data
}

export async function archiveRoadmap(roadmapId) {
  const { data } = await api.post(`/roadmaps/${roadmapId}/archive`)
  return data
}

export async function retryRoadmapEnrichment(roadmapId) {
  const { data } = await api.post(`/roadmaps/${roadmapId}/enrich`)
  return data
}

export async function deleteRoadmap(roadmapId) {
  await api.delete(`/roadmaps/${roadmapId}`)
}
