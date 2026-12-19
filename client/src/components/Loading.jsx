import { Spinner } from '@/components/ui/spinner'

export function Loading({ label = 'Učitavanje...' }) {
  return (
    <div role="status" className="flex items-center justify-center gap-3 px-4 py-8 text-muted-foreground">
      <Spinner role="presentation" aria-hidden="true" className="size-6 text-primary" />
      {label}
    </div>
  )
}
