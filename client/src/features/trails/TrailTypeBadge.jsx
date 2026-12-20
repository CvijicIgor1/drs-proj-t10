import { cn } from 'cn'
import { labelOf, TRAIL_TYPES } from './options'

export function TrailTypeBadge({ type, className }) {
  return (
    <span
      className={cn(
        'rounded-full bg-secondary px-3.5 py-1.5 text-sm font-bold text-secondary-foreground',
        className,
      )}
    >
      {labelOf(TRAIL_TYPES, type)}
    </span>
  )
}
