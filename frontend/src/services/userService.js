import api from './api.js'

export async function getMyProfile(signal) {
  const response = await api.get('/users/me', { signal })
  return response.data
}

export async function updateMyProfile(payload) {
  const response = await api.put('/users/me', payload)
  return response.data
}
