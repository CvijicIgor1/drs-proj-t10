import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { ErrorMessage } from '@/components/ErrorMessage'
import { Loading } from '@/components/Loading'
import { useAuth } from './useAuth'

/** Stranice samo za prijavljene. Neprijavljen korisnik ide na prijavu, a posle nje nazad. */
export function ProtectedRoute() {
  const { user, status, error, retry } = useAuth()
  const location = useLocation()

  if (status === 'loading') return <Loading label="Provera prijave..." />
  if (status === 'error') {
    return <ErrorMessage error={error} title="Prijava nije proverena" onRetry={retry} />
  }
  if (!user) return <Navigate to="/prijava" replace state={{ from: location }} />
  return <Outlet />
}