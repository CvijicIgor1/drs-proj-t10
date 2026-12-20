import { cn } from 'cn'
import { useCountUp } from '@/hooks/useCountUp'
import { formatDuration, formatKm, formatMeters } from '@/utils/format'
import { DIFFICULTIES, labelOf } from './options'

function Stat({ label, className, children }) {
  return (
    <div className={cn('flex flex-col-reverse justify-end rounded-2xl bg-muted px-5 py-4', className)}>
      <dt className="text-muted-foreground">{label}</dt>
      <dd className="text-[22px] leading-tight font-extrabold text-primary tabular-nums sm:text-[28px]">{children}</dd>
    </div>
  )
}

function CountedValue({ value, format }) {
  const current = useCountUp(value)
  return (
    <>
      <span aria-hidden="true">{format(current)}</span>
      <span className="sr-only">{format(value)}</span>
    </>
  )
}

export function TrailStats({ trail }) {
  return (
    <dl className="grid grid-cols-2 gap-3.5 md:grid-cols-3 lg:grid-cols-5">
      <Stat label="Dužina">
        <CountedValue value={trail.length_km} format={formatKm} />
      </Stat>
      <Stat label="Uspon">
        <CountedValue value={trail.elevation_gain_m} format={formatMeters} />
      </Stat>
      <Stat label="Najviša tačka">
        <CountedValue value={trail.peak_elevation_m} format={formatMeters} />
      </Stat>
      <Stat label="Trajanje">
        <CountedValue value={trail.duration_min} format={formatDuration} />
      </Stat>
      <Stat label="Težina" className="col-span-2 md:col-span-1">
        {labelOf(DIFFICULTIES, trail.difficulty)}
      </Stat>
    </dl>
  )
}
