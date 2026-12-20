import { cn } from 'cn'
import { X } from 'lucide-react'
import { useCallback } from 'react'
import { useSearchParams } from 'react-router-dom'
import { getTrails } from '@/api/trails'
import { EmptyState } from '@/components/EmptyState'
import { ErrorMessage } from '@/components/ErrorMessage'
import { Loading } from '@/components/Loading'
import { Pagination } from '@/components/Pagination'
import { Button } from '@/components/ui/button'
import { hasFilters, PER_PAGE, readFilters, writeFilters } from '@/features/trails/filters'
import { TrailFilters } from '@/features/trails/TrailFilters'
import { TrailGrid } from '@/features/trails/TrailGrid'
import { useApi } from '@/hooks/useApi'
import { plural } from '@/utils/format'

/** Filteri i broj stranice su samo u adresi, pa rade link, osvežavanje i „nazad“. */
export function TrailsPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const query = searchParams.toString()
  const filters = readFilters(searchParams)

  const request = useCallback(
    (options) =>
      getTrails({ ...readFilters(new URLSearchParams(query)), per_page: PER_PAGE }, options),
    [query],
  )
  const { data, error, loading, reload } = useApi(request)

  // Svaka izmena filtera vraća na prvu stranicu.
  const change = (changes, options) =>
    setSearchParams(writeFilters({ ...filters, page: 1, ...changes }), options)
  const reset = () => setSearchParams(writeFilters({ sort: filters.sort }))

  return (
    <div className="grid grid-cols-1 gap-8">
      <h1>Staze</h1>
      <TrailFilters filters={filters} onChange={change} onReset={reset} />

      {filters.author_id && (
        <Button
          variant="outline"
          className="h-11 w-fit"
          onClick={() => change({ author_id: undefined })}
        >
          <AuthorName trails={data?.items} authorId={filters.author_id} />
          <X aria-hidden="true" />
          <span className="sr-only">Ukloni filter</span>
        </Button>
      )}

      {error && <ErrorMessage error={error} title="Staze nisu učitane" onRetry={reload} />}
      {!data && loading && <Loading label="Učitavanje staza..." />}
      {data && (
        <section
          aria-label="Rezultati"
          aria-busy={loading}
          className={cn('grid grid-cols-1 gap-7 transition-opacity', loading && 'opacity-60')}
        >
          <p role="status" className="text-muted-foreground">
            {data.total > 0 && `Ukupno: ${plural(data.total, 'staza', 'staze', 'staza')}`}
          </p>
          <Results data={data} filters={filters} onReset={reset} onChange={change} />
        </section>
      )}
    </div>
  )
}

function AuthorName({ trails, authorId }) {
  const author = trails?.find((trail) => trail.author.id === authorId)?.author
  return author ? `Autor: ${author.first_name} ${author.last_name}` : 'Staze jednog autora'
}

function Results({ data, filters, onReset, onChange }) {
  if (data.items.length > 0) {
    return (
      <>
        <TrailGrid trails={data.items} />
        <Pagination
          page={data.page}
          perPage={data.per_page}
          total={data.total}
          onPageChange={(page) => onChange({ page })}
        />
      </>
    )
  }
  if (data.total > 0) {
    return (
      <EmptyState title="Ova stranica je prazna" description="Nema toliko staza u listi.">
        <Button onClick={() => onChange({ page: 1 })}>Na prvu stranicu</Button>
      </EmptyState>
    )
  }
  if (hasFilters(filters)) {
    return (
      <EmptyState
        title="Nema takvih staza"
        description="Nijedna staza ne odgovara izabranim filterima. Promenite ih ili pogledajte sve staze."
      >
        <Button onClick={onReset}>Prikaži sve staze</Button>
      </EmptyState>
    )
  }
  return (
    <EmptyState title="Još nema staza" description="Ovde će se pojaviti kada ih autori objave." />
  )
}
