import { cn } from 'cn'
import { Check, X } from 'lucide-react'
import { Link } from 'react-router-dom'
import { formatDate, plural } from '@/utils/format'
import { FLAGS, labelOf, SEASONS, TIMES_OF_DAY } from './options'

export function TrailFlags({ trail }) {
  return (
    <ul className="grid gap-3 sm:grid-cols-2">
      {FLAGS.map(({ name, yes, no }) => {
        const Icon = trail[name] ? Check : X
        return (
          <li
            key={name}
            className={cn('flex items-center gap-3', !trail[name] && 'text-muted-foreground')}
          >
            <span
              className={cn(
                'grid size-8 shrink-0 place-items-center rounded-full',
                trail[name] ? 'bg-secondary text-primary' : 'bg-muted',
              )}
            >
              <Icon aria-hidden="true" className="size-4.5" />
            </span>
            {trail[name] ? yes : no}
          </li>
        )
      })}
    </ul>
  )
}

export function TrailEquipment({ equipment }) {
  if (equipment.length === 0) {
    return <p className="text-muted-foreground">Autor nije naveo posebnu opremu.</p>
  }
  return (
    <ul className="flex flex-wrap gap-2.5">
      {equipment.map((item, index) => (
        <li key={index} className="rounded-full bg-muted px-4 py-2 font-medium wrap-anywhere">
          {item}
        </li>
      ))}
    </ul>
  )
}

const people = (count) => plural(count, 'osoba', 'osobe', 'osoba')

const groupSize = ({ group_size_min: min, group_size_max: max }) =>
  min === max ? people(min) : `od ${min} do ${people(max)}`

/** Bela kartica sa preporukama autora. */
export function TrailRecommendations({ trail }) {
  const rows = [
    ['Sezona', trail.seasons.map((season) => labelOf(SEASONS, season)).join(', ')],
    ['Polazak', labelOf(TIMES_OF_DAY, trail.start_time_of_day)],
    ['Veličina grupe', groupSize(trail)],
    ['Koordinate najviše tačke', `${trail.peak_lat}, ${trail.peak_lon}`],
    ['Objavljeno', formatDate(trail.created_at)],
  ]

  return (
    <section className="rounded-2xl bg-card p-6 shadow-float">
      <h2 className="mb-4 text-xl sm:text-xl">Preporuke</h2>
      <dl className="grid gap-3.5">
        {rows.map(([label, value]) => (
          <div key={label}>
            <dt className="text-sm text-muted-foreground">{label}</dt>
            <dd className="font-semibold tabular-nums">{value}</dd>
          </div>
        ))}
      </dl>
      <Link
        to={`/staze?author_id=${trail.author.id}`}
        viewTransition
        className="mt-3 inline-flex min-h-11 items-center font-bold text-primary underline underline-offset-4"
      >
        Sve staze ovog autora
      </Link>
    </section>
  )
}
