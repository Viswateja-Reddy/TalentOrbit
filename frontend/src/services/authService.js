import api from './api.js'

export async function registerRequest({ full_name, email, password }) {
  const response = await api.post('/auth/register', { full_name, email, password })
  return response.data
}

export async function loginRequest({ email, password }) {
  const response = await api.post('/auth/login', { email, password })
  return response.data
}

export async function logoutRequest() {
  const response = await api.post('/auth/logout')
  return response.data
}

export async function logoutAllRequest() {
  const response = await api.post('/auth/logout-all')
  return response.data
}

export async function changePasswordRequest({ current_password, new_password }) {
  const response = await api.post('/auth/change-password', {
    current_password,
    new_password,
  })
  return response.data
}
