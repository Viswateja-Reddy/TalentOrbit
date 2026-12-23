import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  loginRequest,
  logoutAllRequest,
  logoutRequest,
  registerRequest,
} from '../services/authService.js'
import { getMySkills } from '../services/skillService.js'
import {
  clearTokens,
  setOnSessionExpired,
  setTokens,
} from '../services/tokenStore.js'
import { getMyProfile } from '../services/userService.js'
import { AuthContext } from './authContextInstance.js'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [skills, setSkills] = useState([])
  const [isInitializing, setIsInitializing] = useState(false)
  const [sessionNotice, setSessionNotice] = useState('')

  const clearAuthState = useCallback((notice = '') => {
    clearTokens()
    setUser(null)
    setSkills([])
    setSessionNotice(notice)
  }, [])

  useEffect(() => {
    setOnSessionExpired(() => {
      setUser(null)
      setSkills([])
      setSessionNotice('Your session has expired. Please sign in again.')
    })
    return () => setOnSessionExpired(null)
  }, [])

  const refreshProfileAndSkills = useCallback(async () => {
    const [profileData, skillsData] = await Promise.all([
      getMyProfile(),
      getMySkills().catch(() => []),
    ])
    setUser(profileData)
    setSkills(Array.isArray(skillsData) ? skillsData : [])
    return { profile: profileData, skills: Array.isArray(skillsData) ? skillsData : [] }
  }, [])

  const register = useCallback(async ({ full_name, email, password }) => {
    setIsInitializing(true)
    setSessionNotice('')
    try {
      const data = await registerRequest({ full_name, email, password })
      setTokens(data.access_token, data.refresh_token)
      setUser(data.user)
      setSkills([])
      return data
    } finally {
      setIsInitializing(false)
    }
  }, [])

  const login = useCallback(async ({ email, password }) => {
    setIsInitializing(true)
    setSessionNotice('')
    try {
      const data = await loginRequest({ email, password })
      setTokens(data.access_token, data.refresh_token)
      setUser(data.user)
      try {
        const fetchedSkills = await getMySkills()
        setSkills(Array.isArray(fetchedSkills) ? fetchedSkills : [])
      } catch {
        setSkills([])
      }
      return data
    } finally {
      setIsInitializing(false)
    }
  }, [])

  const logout = useCallback(async () => {
    let serverConfirmed = true
    try {
      await logoutRequest()
    } catch {
      serverConfirmed = false
    } finally {
      clearAuthState('')
    }
    return { serverConfirmed }
  }, [clearAuthState])

  const logoutAll = useCallback(async () => {
    let serverConfirmed = true
    try {
      await logoutAllRequest()
    } catch {
      serverConfirmed = false
    } finally {
      clearAuthState('')
    }
    return { serverConfirmed }
  }, [clearAuthState])

  const value = useMemo(
    () => ({
      user,
      skills,
      isAuthenticated: Boolean(user),
      isInitializing,
      sessionNotice,
      setUser,
      setSkills,
      setSessionNotice,
      clearAuthState,
      refreshProfileAndSkills,
      register,
      login,
      logout,
      logoutAll,
    }),
    [
      user,
      skills,
      isInitializing,
      sessionNotice,
      clearAuthState,
      refreshProfileAndSkills,
      register,
      login,
      logout,
      logoutAll,
    ],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
