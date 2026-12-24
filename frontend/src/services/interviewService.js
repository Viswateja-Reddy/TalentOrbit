import api from './api.js'

export async function getInterviewContextResumes() {
  const { data } = await api.get('/interviews/context/resumes')
  return data
}

export async function getInterviewContextAssessments() {
  const { data } = await api.get('/interviews/context/assessments')
  return data
}

export async function getInterviewOptions() {
  const { data } = await api.get('/interviews/options')
  return data
}

export async function getInterviewOverview() {
  const { data } = await api.get('/interviews/overview')
  return data
}

export async function previewInterview(payload) {
  const { data } = await api.post('/interviews/preview', payload)
  return data
}

export async function getInterviewAvailability(payload) {
  const { data } = await api.post('/interviews/availability', payload)
  return data
}

export async function getInterviewTranscript(interviewId) {
  const { data } = await api.get(`/interviews/${interviewId}/transcript`)
  return data
}

export async function retryInterviewEvaluation(interviewId) {
  const { data } = await api.post(`/interviews/${interviewId}/retry-evaluation`)
  return data
}

export async function deleteInterview(interviewId) {
  const { data } = await api.delete(`/interviews/${interviewId}`)
  return data
}

export async function generateInterview(payload) {
  const { data } = await api.post('/interviews/generate', payload)
  return data
}

export async function startInterview(interviewId) {
  const { data } = await api.post(`/interviews/${interviewId}/start`)
  return data
}

export async function getInterviewSession(interviewId) {
  const { data } = await api.get(`/interviews/${interviewId}/session`)
  return data
}

export async function saveInterviewDraft(interviewId, turnId, draftAnswer, inputMode = 'text') {
  const { data } = await api.put(`/interviews/${interviewId}/turns/${turnId}/draft`, {
    draft_answer: draftAnswer,
    input_mode: inputMode,
  })
  return data
}

export async function submitInterviewAnswer(interviewId, turnId, answerText, inputMode = 'text') {
  const { data } = await api.post(`/interviews/${interviewId}/turns/${turnId}/answer`, {
    answer_text: answerText,
    input_mode: inputMode,
  })
  return data
}

export async function skipInterviewTurn(interviewId, turnId) {
  const { data } = await api.post(`/interviews/${interviewId}/turns/${turnId}/skip`)
  return data
}

export async function pauseInterview(interviewId) {
  const { data } = await api.post(`/interviews/${interviewId}/pause`)
  return data
}

export async function resumeInterview(interviewId) {
  const { data } = await api.post(`/interviews/${interviewId}/resume`)
  return data
}

export async function finishInterview(interviewId) {
  const { data } = await api.post(`/interviews/${interviewId}/finish`)
  return data
}

export async function abandonInterview(interviewId) {
  const { data } = await api.post(`/interviews/${interviewId}/abandon`)
  return data
}

export async function getInterviewReport(interviewId) {
  const { data } = await api.get(`/interviews/${interviewId}/report`)
  return data
}

export async function getInterviewHistory(params = {}) {
  const { data } = await api.get('/interviews/history', { params })
  return data
}

export async function getInterviewAnalytics(params = {}) {
  const { data } = await api.get('/interviews/analytics', { params })
  return data
}

export async function getFullInterviewAnalytics(params = {}) {
  const { data } = await api.get('/interviews/analytics/full', { params })
  return data
}

export async function getInterviewWeaknesses() {
  const { data } = await api.get('/interviews/weaknesses')
  return data
}

export async function getCompanyInterviewContext(companyId) {
  const { data } = await api.get(`/interviews/companies/${companyId}/context`)
  return data
}

export async function getSimulationTemplates() {
  const { data } = await api.get('/interviews/simulations/templates')
  return data
}

export async function listSimulations() {
  const { data } = await api.get('/interviews/simulations')
  return data
}

export async function createSimulation(payload) {
  const { data } = await api.post('/interviews/simulations', payload)
  return data
}

export async function getSimulation(simulationId) {
  const { data } = await api.get(`/interviews/simulations/${simulationId}`)
  return data
}

export async function startSimulationRound(simulationId, roundId) {
  const { data } = await api.post(`/interviews/simulations/${simulationId}/rounds/${roundId}/start`)
  return data
}

export async function abandonSimulation(simulationId) {
  const { data } = await api.post(`/interviews/simulations/${simulationId}/abandon`)
  return data
}

export async function createAnswerRevision(responseId, payload) {
  const { data } = await api.post(`/interviews/responses/${responseId}/revisions`, payload)
  return data
}

export async function listAnswerRevisions(responseId) {
  const { data } = await api.get(`/interviews/responses/${responseId}/revisions`)
  return data
}

export async function listBookmarks(params = {}) {
  const { data } = await api.get('/interviews/bookmarks', { params })
  return data
}

export async function createBookmark(payload) {
  const { data } = await api.post('/interviews/bookmarks', payload)
  return data
}

export async function updateBookmark(bookmarkId, payload) {
  const { data } = await api.patch(`/interviews/bookmarks/${bookmarkId}`, payload)
  return data
}

export async function deleteBookmark(bookmarkId) {
  const { data } = await api.delete(`/interviews/bookmarks/${bookmarkId}`)
  return data
}

export async function listCollections() {
  const { data } = await api.get('/interviews/collections')
  return data
}

export async function createCollection(payload) {
  const { data } = await api.post('/interviews/collections', payload)
  return data
}

export async function addBookmarkToCollection(collectionId, bookmarkId) {
  const { data } = await api.post(`/interviews/collections/${collectionId}/items`, { bookmark_id: bookmarkId })
  return data
}

export async function deleteCollection(collectionId) {
  const { data } = await api.delete(`/interviews/collections/${collectionId}`)
  return data
}

export async function listImprovementPlans() {
  const { data } = await api.get('/interviews/improvement-plans')
  return data
}

export async function generateImprovementPlan(payload) {
  const { data } = await api.post('/interviews/improvement-plans', payload)
  return data
}

export async function toggleImprovementActivity(activityId, isCompleted) {
  const { data } = await api.patch(`/interviews/improvement-plans/activities/${activityId}`, {
    is_completed: isCompleted,
  })
  return data
}

export async function compareInterviews(interviewIdA, interviewIdB) {
  const { data } = await api.post('/interviews/compare', {
    interview_id_a: interviewIdA,
    interview_id_b: interviewIdB,
  })
  return data
}
