import { cn } from 'cn'
import { Star } from 'lucide-react'
import { formatRating } from '@/utils/format'

/** Zvezdica sa prosekom, ili tekst dok staza nema ocena. */
export function TrailRating({ average, className }) {
  if (average === null) {
    return <span className={cn('text-sm text-muted-foreground', className)}>Još nema ocena</span>
  }
  return (
    <span className={cn('inline-flex items-center gap-1.5 font-bold tabular-nums', className)}>
      <Star aria-hidden="true" className="size-4 fill-current text-star" />
      <span className="sr-only">Prosečna ocena</span>
      {formatRating(average)}
    </span>
  )
}
