import { useCallback, useEffect, useMemo, useState } from 'react'
import { toast } from 'sonner'
import { loginUser, logoutUser } from '@/api/auth'
import { setUnauthorizedHandler } from '@/api/session'
import { clearToken, getToken, setToken } from '@/api/token'
import { getCurrentUser } from '@/api/users'
import { useSocket } from '@/hooks/useSocket'
import { AuthContext } from './authContext'

/**
 * Čuva prijavljenog korisnika. status: 'loading' dok se proverava sačuvan token,
 * 'ready' kad se zna ko je prijavljen (user može biti null) i 'error' ako provera
 * nije uspela iz drugog razloga osim isteka tokena (token ostaje sačuvan).
 */
export function AuthProvider({ children }) {
  const { connectSocket, disconnectSocket } = useSocket()
  const [state, setState] = useState(() => ({
    user: null,
    status: getToken() ? 'loading' : 'ready',
    error: null,
  }))
  const [attempt, setAttempt] = useState(0)

  // Odgovor 401 na bilo kom pozivu osim prijave i odjave odjavljuje korisnika.
  useEffect(() => {
    setUnauthorizedHandler(() => {
      if (!getToken()) return
      clearToken()
      disconnectSocket()
      setState({ user: null, status: 'ready', error: null })
      toast.info('Sesija je istekla. Prijavite se ponovo.')
    })
    return () => setUnauthorizedHandler(null)
  }, [disconnectSocket])

  // Pri učitavanju aplikacije proverava da li sačuvan token još važi.
  useEffect(() => {
    if (!getToken()) return undefined
    const controller = new AbortController()
    getCurrentUser({ signal: controller.signal }).then(
      (user) => {
        if (!controller.signal.aborted) setState({ user, status: 'ready', error: null })
      },
      (error) => {
        if (controller.signal.aborted) return
        // Kod 401 je token već obrisan; druge greške ga ne diraju.
        setState({ user: null, status: getToken() ? 'error' : 'ready', error })
      },
    )
    return () => controller.abort()
  }, [attempt])

  const login = useCallback(async (credentials) => {
    const { access_token: token, user } = await loginUser(credentials)
    setToken(token)
    connectSocket(token)
    setState({ user, status: 'ready', error: null })
    return user
  }, [connectSocket])

  const logout = useCallback(async () => {
    try {
      await logoutUser()
    } catch {
      // Lokalni podaci se brišu i kad poziv ne uspe.
    }
    disconnectSocket()
    clearToken()
    setState({ user: null, status: 'ready', error: null })
  }, [disconnectSocket])

  const refreshUser = useCallback(async () => {
    const user = await getCurrentUser()
    setState((current) => ({ ...current, user }))
    return user
  }, [])

  const retry = useCallback(() => {
    setState((current) => ({ ...current, status: 'loading', error: null }))
    setAttempt((value) => value + 1)
  }, [])

  const value = useMemo(
    () => ({ ...state, login, logout, refreshUser, retry }),
    [state, login, logout, refreshUser, retry],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
