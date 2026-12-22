import { ChevronLeft } from 'lucide-react'
import { useCallback } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import { getTrail } from '@/api/trails'
import { EmptyState } from '@/components/EmptyState'
import { ErrorMessage } from '@/components/ErrorMessage'
import { Loading } from '@/components/Loading'
import { PageSection } from '@/components/PageSection'
import { Button } from '@/components/ui/button'
import { TrailComments } from '@/features/comments/TrailComments'
import { TrailEquipment, TrailFlags, TrailRecommendations } from '@/features/trails/TrailInfo'
import { TrailOwnerActions } from '@/features/trails/TrailOwnerActions'
import { TrailPhoto } from '@/features/trails/TrailPhoto'
import { TrailRating } from '@/features/trails/TrailRating'
import { TrailStats } from '@/features/trails/TrailStats'
import { TrailSteps } from '@/features/trails/TrailSteps'
import { TrailTypeBadge } from '@/features/trails/TrailTypeBadge'
import { TrailViewerCard } from '@/features/trails/TrailViewerCard'
import { useTrailViewer } from '@/features/trails/useTrailViewer'
import { useApi } from '@/hooks/useApi'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { usePageTitle } from '@/hooks/usePageTitle'
import { plural } from '@/utils/format'

export function TrailPage() {
  const { id } = useParams()
  return <Trail key={id} id={id} />
}

function Trail({ id }) {
  const { state } = useLocation()
  const request = useCallback((options) => getTrail(id, options), [id])
  const { data: trail, error, reload } = useApi(request)
  const imageUrl = trail?.image_url ?? state?.imageUrl
  usePageTitle(trail?.name)

  if (error?.status === 404) return <TrailNotFound />

  return (
    <article>
      <Link
        to="/staze"
        viewTransition
        className="mb-4 inline-flex min-h-11 items-center gap-1.5 font-bold text-primary"
      >
        <ChevronLeft aria-hidden="true" className="size-5" />
        Sve staze
      </Link>
      {error && <ErrorMessage error={error} title="Staza nije učitana" onRetry={reload} />}
      {!error && imageUrl && (
        <TrailPhoto
          src={imageUrl}
          alt={trail ? `Fotografija staze ${trail.name}` : ''}
          className="h-72.5 w-full rounded-2xl md:h-115"
          style={{ viewTransitionName: 'trail-photo' }}
        />
      )}
      {!error && !trail && <Loading label="Učitavanje staze..." />}
      {trail && <TrailContent trail={trail} />}
    </article>
  )
}

function TrailNotFound() {
  return (
    <>
      <h1 className="mb-6">Staza ne postoji</h1>
      <EmptyState
        title="Ove staze nema"
        description="Adresa nije ispravna ili je autor obrisao stazu."
      >
        <Button asChild>
          <Link to="/staze" viewTransition>
            Pogledaj sve staze
          </Link>
        </Button>
      </EmptyState>
    </>
  )
}

function TrailContent({ trail }) {
  const user = useCurrentUser()
  const viewer = useTrailViewer(trail)
  const isOwner = user?.id === trail.author.id
  // Administrator ne ocenjuje, ne dodaje u omiljene, ne prati i ne komentariše.
  const isAdmin = user?.role === 'administrator'

  return (
    <>
      <header className="mt-6 flex flex-wrap items-end justify-between gap-5">
        <div className="min-w-0">
          <TrailTypeBadge type={trail.trail_type} className="inline-block" />
          <h1 className="mt-3">{trail.name}</h1>
          <TrailSummary trail={trail} rating={viewer.rating} favorite={viewer.favorite} />
        </div>
        {isOwner && <TrailOwnerActions trail={trail} />}
      </header>

      <div className="mt-8">
        <TrailStats trail={trail} />
      </div>

      <div className="mt-12 grid grid-cols-1 gap-12 lg:grid-cols-[minmax(0,1fr)_320px] lg:items-start">
        {/* Nove celine (#21 prelasci, #28 uslovi na vrhu) idu ovde,
            svaka u svom PageSection i sa svojim učitavanjem. */}
        <div className="grid grid-cols-1 gap-12">
          <PageSection title="Deonice">
            <TrailSteps steps={trail.steps} />
          </PageSection>
          <PageSection title="Oprema">
            <TrailEquipment equipment={trail.equipment} />
          </PageSection>
          <PageSection title="Dobro je znati">
            <TrailFlags trail={trail} />
          </PageSection>
          <PageSection title="Komentari">
            <TrailComments trailId={trail.id} canComment={!isAdmin} />
          </PageSection>
        </div>
        <aside className="grid gap-6">
          {!isAdmin && <TrailViewerCard viewer={viewer} isOwner={isOwner} />}
          <TrailRecommendations trail={trail} />
        </aside>
      </div>
    </>
  )
}

/** `rating` i `favorite` su trenutno stanje iz useTrailViewer, pa se menjaju odmah. */
function TrailSummary({ trail, rating, favorite }) {
  const { author } = trail
  const { rating_count: ratings } = rating
  const { favorites_count: favorites } = favorite

  return (
    <p className="mt-3 flex flex-wrap items-center gap-x-2 gap-y-1">
      <TrailRating average={rating.rating_avg} className="text-base" />
      {ratings > 0 && <span>{plural(ratings, 'ocena', 'ocene', 'ocena')}</span>}
      <span>· {trail.massif.name}</span>
      <span>
        · autor:{' '}
        <Link
          to={`/autori/${author.id}`}
          viewTransition
          className="font-bold text-primary underline underline-offset-4"
        >
          {author.first_name} {author.last_name}
        </Link>
      </span>
      {favorites > 0 && (
        <span>· u omiljenim kod {plural(favorites, 'osobe', 'osobe', 'osoba')}</span>
      )}
    </p>
  )
}
