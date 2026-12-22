import { cn } from 'cn'
import { BellOff, Heart } from 'lucide-react'
import { useCallback, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { toast } from 'sonner'
import { setFavorite, setFollowing } from '@/api/trails'
import { getFavorites, getFollows } from '@/api/users'
import { EmptyState } from '@/components/EmptyState'
import { ErrorMessage } from '@/components/ErrorMessage'
import { Loading } from '@/components/Loading'
import { Pagination } from '@/components/Pagination'
import { Button } from '@/components/ui/button'
import { TrailGrid } from '@/features/trails/TrailGrid'
import { useApi } from '@/hooks/useApi'
import { plural } from '@/utils/format'

const PER_PAGE = 12

const LISTS = {
  omiljene: {
    label: 'Omiljene',
    load: getFavorites,
    remove: (id) => setFavorite(id, false),
    Icon: Heart,
    iconClass: 'fill-accent text-star',
    removeLabel: (trail) => `Ukloni „${trail.name}“ iz omiljenih`,
    removed: 'Staza je uklonjena iz omiljenih.',
    failed: 'Staza nije uklonjena iz omiljenih.',
    empty: 'Još nemate omiljenih staza',
    emptyHint: 'Na stranici staze izaberite „Dodaj u omiljene“ i staza će se pojaviti ovde.',
  },
  pratim: {
    label: 'Pratim',
    load: getFollows,
    remove: (id) => setFollowing(id, false),
    Icon: BellOff,
    iconClass: 'text-primary',
    removeLabel: (trail) => `Prestani da pratiš „${trail.name}“`,
    removed: 'Više ne pratite stazu.',
    failed: 'Praćenje nije prekinuto.',
    empty: 'Još ne pratite nijednu stazu',
    emptyHint: 'Praćenjem staze dobijate obaveštenja o novim prelascima i upozorenja o nevremenu.',
  },
}

/** Lista i stranica su u adresi, pa rade osvežavanje i „nazad“. */
export function MyTrailsPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const listName = searchParams.get('lista') === 'pratim' ? 'pratim' : 'omiljene'
  const page = Math.max(1, Number.parseInt(searchParams.get('page'), 10) || 1)

  const changePage = (next) =>
    setSearchParams({ ...(listName === 'pratim' && { lista: 'pratim' }), page: String(next) })

  return (
    <div className="grid grid-cols-1 gap-8">
      <h1>Moje staze</h1>
      <nav aria-label="Liste staza" className="flex flex-wrap gap-2.5">
        {Object.entries(LISTS).map(([name, list]) => (
          <Button
            key={name}
            asChild
            variant={name === listName ? 'default' : 'outline'}
            className="rounded-full"
          >
            <Link
              to={{ search: name === 'pratim' ? '?lista=pratim' : '' }}
              aria-current={name === listName ? 'page' : undefined}
            >
              {list.label}
            </Link>
          </Button>
        ))}
      </nav>
      <TrailList
        key={`${listName}-${page}`}
        list={LISTS[listName]}
        page={page}
        onPageChange={changePage}
      />
    </div>
  )
}

function TrailList({ list, page, onPageChange }) {
  const request = useCallback(
    (options) => list.load({ page, per_page: PER_PAGE }, options),
    [list, page],
  )
  const { data, error, loading, reload } = useApi(request)
  // Uklonjene staze nestaju odmah; ako zahtev ne uspe, vraćaju se.
  const [removed, setRemoved] = useState(() => new Set())

  const remove = async (trail) => {
    setRemoved((current) => new Set(current).add(trail.id))
    try {
      await list.remove(trail.id)
    } catch (reason) {
      setRemoved((current) => {
        const next = new Set(current)
        next.delete(trail.id)
        return next
      })
      toast.error(list.failed, { description: reason.message })
      return
    }
    toast.success(list.removed)
  }

  if (error) return <ErrorMessage error={error} title="Staze nisu učitane" onRetry={reload} />
  if (!data) return <Loading label="Učitavanje staza..." />

  const items = data.items.filter((trail) => !removed.has(trail.id))
  const total = data.total - (data.items.length - items.length)

  if (items.length === 0) {
    if (total > 0) {
      return (
        <EmptyState
          title="Ova stranica je prazna"
          description="Ostale staze su na drugim stranicama."
        >
          <Button onClick={() => (page === 1 ? reload() : onPageChange(1))}>
            Na prvu stranicu
          </Button>
        </EmptyState>
      )
    }
    return (
      <EmptyState title={list.empty} description={list.emptyHint}>
        <Button asChild>
          <Link to="/staze" viewTransition>
            Pogledaj staze
          </Link>
        </Button>
      </EmptyState>
    )
  }

  const { Icon } = list
  return (
    <section
      aria-label={list.label}
      aria-busy={loading}
      className={cn('grid grid-cols-1 gap-7 transition-opacity', loading && 'opacity-60')}
    >
      <p role="status" className="text-muted-foreground">
        Ukupno: {plural(total, 'staza', 'staze', 'staza')}
      </p>
      <TrailGrid
        trails={items}
        renderAction={(trail) => (
          <Button
            variant="light"
            size="icon"
            aria-label={list.removeLabel(trail)}
            className="shadow-sm"
            onClick={() => remove(trail)}
          >
            <Icon aria-hidden="true" className={list.iconClass} />
          </Button>
        )}
      />
      <Pagination
        page={data.page}
        perPage={data.per_page}
        total={total}
        onPageChange={onPageChange}
      />
    </section>
  )
}
