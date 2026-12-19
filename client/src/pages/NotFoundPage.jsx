import { Link } from 'react-router-dom'
import { EmptyState } from '@/components/EmptyState'
import { Button } from '@/components/ui/button'

export function NotFoundPage() {
  return (
    <>
      <h1 className="mb-6">Stranica ne postoji</h1>
      <EmptyState
        title="Ovde nema staze (404)"
        description="Adresa nije ispravna ili je stranica uklonjena."
      >
        <Button asChild>
          <Link to="/" viewTransition>
            Nazad na početnu
          </Link>
        </Button>
      </EmptyState>
    </>
  )
}
