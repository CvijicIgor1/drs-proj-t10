import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { Loading } from '@/components/Loading'
import { redirectPath } from './redirect'
import { useAuth } from './useAuth'

/** Prijava i registracija: prijavljen korisnik ide dalje, na stranicu koju je tražio. */
export function GuestRoute() {
  const { user, status } = useAuth()
  const { state } = useLocation()

  if (status === 'loading') return <Loading label="Provera prijave..." />
  if (user) return <Navigate to={redirectPath(state?.from)} replace />
  return <Outlet />
}