import { Link, useMatches } from 'react-router-dom'
import { EmptyState } from '@/components/EmptyState'
import { Button } from '@/components/ui/button'

/** Privremeni sadržaj za rute čije stranice još nisu napravljene. */
export function PlaceholderPage() {
  const title = useMatches().at(-1).handle.title

  return (
    <>
      <h1 className="mb-6">{title}</h1>
      <EmptyState
        title="Ova stranica je još u izradi"
        description="Uskoro će biti dostupna. Do tada možete da se vratite na početnu."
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
