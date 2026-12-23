import { createContext, useCallback, useEffect, useState } from 'react'
import {
  getMe,
  login as apiLogin,
  logout as apiLogout,
  logoutAll as apiLogoutAll,
  signup as apiSignup,
} from '../api.js'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    getMe()
      .then(u => { if (active) { setUser(u); setLoading(false) } })
      .catch(() => { if (active) { setUser(null); setLoading(false) } })
    return () => { active = false }
  }, [])

  const login = useCallback(async (identifier, password) => {
    const u = await apiLogin(identifier, password)
    setUser(u)
    return u
  }, [])

  const signup = useCallback(async (username, email, password) => {
    const u = await apiSignup(username, email, password)
    setUser(u)
    return u
  }, [])

  const logout = useCallback(async () => {
    try {
      await apiLogout()
    } finally {
      setUser(null)
    }
  }, [])

  const logoutAll = useCallback(async () => {
    await apiLogoutAll()
    setUser(null)
  }, [])

  return (
    <AuthContext.Provider value={{ user, loading, login, signup, logout, logoutAll }}>
      {children}
    </AuthContext.Provider>
  )
}

export default AuthContext
