import { useCallback } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { toast } from 'sonner'
import { getTrail, updateTrail } from '@/api/trails'
import { EmptyState } from '@/components/EmptyState'
import { ErrorMessage } from '@/components/ErrorMessage'
import { Loading } from '@/components/Loading'
import { Button } from '@/components/ui/button'
import { TrailForm } from '@/features/trails/TrailForm'
import { toFormValues } from '@/features/trails/trailFormSchema'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useApi } from '@/hooks/useApi'
import { usePageTitle } from '@/hooks/usePageTitle'

export function EditTrailPage() {
  const { id } = useParams()
  return <EditTrail key={id} id={id} />
}

function EditTrail({ id }) {
  const navigate = useNavigate()
  const user = useCurrentUser()
  const request = useCallback((options) => getTrail(id, options), [id])
  const { data: trail, error, reload } = useApi(request)
  usePageTitle(trail ? `Izmena: ${trail.name}` : undefined)

  const save = useCallback((payload, image) => updateTrail(id, payload, image), [id])

  const handleSaved = (saved) => {
    toast.success('Izmene su sačuvane.')
    navigate(`/staze/${saved.id}`, { replace: true })
  }

  if (error?.status === 404) {
    return (
      <Message title="Staza ne postoji" description="Adresa nije ispravna ili je staza obrisana.">
        <Button asChild>
          <Link to="/staze" viewTransition>
            Pogledaj sve staze
          </Link>
        </Button>
      </Message>
    )
  }
  if (error) return <ErrorMessage error={error} title="Staza nije učitana" onRetry={reload} />
  if (!trail) return <Loading label="Učitavanje staze..." />

  // Server ionako odbija tuđu izmenu (403), ali forma se ne prikazuje ni direktnom adresom.
  if (trail.author.id !== user?.id) {
    return (
      <Message
        title="Ovu stazu ne možete da menjate"
        description="Stazu menja samo autor koji ju je objavio."
      >
        <Button asChild variant="outline">
          <Link to={`/staze/${trail.id}`} viewTransition>
            Nazad na stazu
          </Link>
        </Button>
      </Message>
    )
  }

  return (
    <div className="grid gap-8">
      <div>
        <h1>Izmena staze</h1>
        <p className="mt-2 text-muted-foreground">{trail.name}</p>
      </div>
      <TrailForm
        defaultValues={toFormValues(trail)}
        currentImageUrl={trail.image_url}
        onSave={save}
        onSaved={handleSaved}
        cancelTo={`/staze/${trail.id}`}
        submitLabel="Sačuvaj izmene"
      />
    </div>
  )
}

function Message({ title, description, children }) {
  return (
    <>
      <h1 className="mb-6">{title}</h1>
      <EmptyState title={title} description={description}>
        {children}
      </EmptyState>
    </>
  )
}
