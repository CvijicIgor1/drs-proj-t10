import { Link, Outlet } from 'react-router-dom'
import { EmptyState } from '@/components/EmptyState'
import { Button } from '@/components/ui/button'
import { useAuth } from './useAuth'

/** Stranice za određene uloge. Mora biti unutar ProtectedRoute-a, pa korisnik postoji. */
export function RoleRoute({ roles }) {
  const { user } = useAuth()

  if (!roles.includes(user.role)) {
    return (
      <>
        <h1 className="mb-6">Nemate pravo pristupa</h1>
        <EmptyState
          title="Ova stranica nije dostupna za vašu ulogu"
          description="Vratite se na početnu ili izaberite neku od stranica iz menija."
        >
          <Button asChild variant="outline">
            <Link to="/" viewTransition>
              Nazad na početnu
            </Link>
          </Button>
        </EmptyState>
      </>
    )
  }
  return <Outlet />
}