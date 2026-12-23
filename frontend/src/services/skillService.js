import api from './api.js'

export async function getMySkills(signal) {
  const response = await api.get('/users/me/skills', { signal })
  return response.data
}

export async function replaceMySkills(skills) {
  const response = await api.put('/users/me/skills', { skills })
  return response.data
}

export async function updateSkillProficiency(userSkillId, proficiencyLevel) {
  const response = await api.patch(`/users/me/skills/${userSkillId}`, {
    proficiency_level: proficiencyLevel,
  })
  return response.data
}
