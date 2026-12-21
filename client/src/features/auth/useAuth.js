import { useContext } from 'react'
import { AuthContext } from './authContext'

/** { user, status, error, login, logout, refreshUser, retry } */
export function useAuth() {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth se koristi samo unutar AuthProvider-a.')
  return value
}