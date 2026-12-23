import api from './api.js'

export async function getRagStatus() {
  const { data } = await api.get('/rag/status')
  return data
}

export async function retrieveKnowledge(payload) {
  const { data } = await api.post('/rag/retrieve', payload)
  return data
}

export async function askKnowledgeAssistant(payload) {
  const { data } = await api.post('/rag/query', payload)
  return data
}

export async function ingestKnowledge({ dryRun = false, reset = false } = {}) {
  const { data } = await api.post('/rag/ingest', null, {
    params: { dry_run: dryRun, reset },
  })
  return data
}
