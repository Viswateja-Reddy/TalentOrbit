import api from './api.js'

export async function getAssessmentOptions() {
  const { data } = await api.get('/assessments/options')
  return data
}

export async function getAssessmentOverview() {
  const { data } = await api.get('/assessments/overview')
  return data
}

export async function getAssessmentRecommendations() {
  const { data } = await api.get('/assessments/recommendations')
  return data
}

export async function previewAssessment(payload) {
  const { data } = await api.post('/assessments/preview', payload)
  return data
}

export async function getAssessmentAvailability(payload) {
  const { data } = await api.post('/assessments/availability', payload)
  return data
}

export async function generateAssessment(payload) {
  const { data } = await api.post('/assessments/generate', payload)
  return data
}

export async function startAssessment(assessmentId) {
  const { data } = await api.post(`/assessments/${assessmentId}/start`)
  return data
}

export async function getAssessmentSession(assessmentId) {
  const { data } = await api.get(`/assessments/${assessmentId}/session`)
  return data
}

export async function saveAssessmentResponse(assessmentId, questionId, payload) {
  const { data } = await api.put(`/assessments/${assessmentId}/responses/${questionId}`, payload)
  return data
}

export async function toggleQuestionReview(assessmentId, questionId, markedForReview) {
  const { data } = await api.patch(`/assessments/${assessmentId}/review/${questionId}`, {
    marked_for_review: markedForReview,
  })
  return data
}

export async function submitAssessment(assessmentId) {
  const { data } = await api.post(`/assessments/${assessmentId}/submit`)
  return data
}

export async function abandonAssessment(assessmentId) {
  const { data } = await api.post(`/assessments/${assessmentId}/abandon`)
  return data
}

export async function getAssessmentResults(assessmentId) {
  const { data } = await api.get(`/assessments/${assessmentId}/results`)
  return data
}

export async function getAssessmentReview(assessmentId) {
  const { data } = await api.get(`/assessments/${assessmentId}/review`)
  return data
}

export async function retryIncorrectQuestions(assessmentId) {
  const { data } = await api.post(`/assessments/${assessmentId}/retry-incorrect`)
  return data
}

export async function reportAssessmentQuestion(assessmentId, questionId, payload) {
  const { data } = await api.post(`/assessments/${assessmentId}/questions/${questionId}/report`, payload)
  return data
}

export async function getAssessmentHistory(params = {}) {
  const { data } = await api.get('/assessments/history', { params })
  return data
}

export async function getAssessmentAnalytics() {
  const { data } = await api.get('/assessments/analytics')
  return data
}

export async function getSkillEvidence(skillId) {
  const { data } = await api.get(`/assessments/skills/${skillId}/evidence`)
  return data
}
