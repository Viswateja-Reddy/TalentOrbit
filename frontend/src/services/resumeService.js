import api from './api.js'

export async function getResumeStatus(signal) {
  const response = await api.get('/resume/status', { signal })
  return response.data
}

export async function uploadResumeFile(file, onUploadProgress) {
  const formData = new FormData()
  formData.append('file', file)
  const response = await api.post('/resume/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress,
    timeout: 30000,
  })
  return response.data
}

export async function listResumes(limit = 20, offset = 0, signal) {
  const response = await api.get('/resume', { params: { limit, offset }, signal })
  return response.data
}

export async function getResumeDetail(resumeId, signal) {
  const response = await api.get(`/resume/${resumeId}`, { signal })
  return response.data
}

export async function getResumeText(resumeId, signal) {
  const response = await api.get(`/resume/${resumeId}/text`, { signal })
  return response.data
}

export async function analyzeResume(resumeId, consent = true) {
  const response = await api.post(
    '/resume/analyze',
    { resume_id: resumeId, consent },
    { timeout: 90000 },
  )
  return response.data
}

export async function getResumeSyncPreview(resumeId, signal) {
  const response = await api.get(`/resume/${resumeId}/sync-preview`, { signal })
  return response.data
}

export async function applyResumeSync(resumeId, payload) {
  const response = await api.post(`/resume/${resumeId}/sync`, payload)
  return response.data
}

export async function deleteResume(resumeId) {
  await api.delete(`/resume/${resumeId}`)
}
