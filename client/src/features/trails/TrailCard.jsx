import { Link, useViewTransitionState } from 'react-router-dom'
import { formatDuration, formatKm, formatMeters } from '@/utils/format'
import { DIFFICULTIES, labelOf } from './options'
import { TrailPhoto } from './TrailPhoto'
import { TrailRating } from './TrailRating'
import { TrailTypeBadge } from './TrailTypeBadge'

/**
 * Kartica staze za sve liste. Cela vodi na stazu; `action` je dugme u gornjem
 * desnom uglu fotografije (srce iz #18) i stoji van linka.
 */
export function TrailCard({ trail, action }) {
  const to = `/staze/${trail.id}`
  const opening = useViewTransitionState(to)

  return (
    <article className="group relative flex h-full flex-col rounded-2xl bg-card shadow-sm ring-1 ring-border transition duration-300 hover:-translate-y-1.5 hover:shadow-lift">
      <div className="relative aspect-4/3 overflow-hidden rounded-t-2xl">
        <TrailPhoto
          src={trail.image_url}
          loading="lazy"
          className="size-full transition-transform duration-500 group-hover:scale-105"
          style={opening ? { viewTransitionName: 'trail-photo' } : undefined}
        />
        <TrailTypeBadge type={trail.trail_type} className="absolute top-3.5 left-3.5" />
      </div>
      <div className="grid gap-1.5 p-5">
        <div className="flex items-start justify-between gap-3">
          <h2 className="min-w-0 text-lg leading-snug font-bold tracking-normal sm:text-lg">
            {/* Adresa fotografije ide uz link, da je stranica staze prikaže pre podataka. */}
            <Link
              to={to}
              state={{ imageUrl: trail.image_url }}
              viewTransition
              className="after:absolute after:inset-0 after:rounded-2xl focus-visible:outline-none focus-visible:after:outline-3 focus-visible:after:outline-offset-2 focus-visible:after:outline-ring"
            >
              {trail.name}
            </Link>
          </h2>
          <TrailRating average={trail.rating_avg} className="mt-0.5 shrink-0" />
        </div>
        <p className="text-muted-foreground">
          {trail.massif.name} · {labelOf(DIFFICULTIES, trail.difficulty)}
        </p>
        <p className="text-muted-foreground">
          {formatKm(trail.length_km)} · uspon {formatMeters(trail.elevation_gain_m)} ·{' '}
          {formatDuration(trail.duration_min)}
        </p>
      </div>
      {action && <div className="absolute top-3 right-3 z-1">{action}</div>}
    </article>
  )
}
