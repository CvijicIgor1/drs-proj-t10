import { cn } from 'cn'
import { useCallback, useState } from 'react'
import { getComments } from '@/api/comments'
import { EmptyState } from '@/components/EmptyState'
import { ErrorMessage } from '@/components/ErrorMessage'
import { Loading } from '@/components/Loading'
import { Pagination } from '@/components/Pagination'
import { UserAvatar } from '@/components/UserAvatar'
import { useApi } from '@/hooks/useApi'
import { formatDate, plural } from '@/utils/format'
import { CommentForm } from './CommentForm'

const PER_PAGE = 10

/**
 * Komentari staze, najnoviji prvi. Novi komentar se odmah dodaje na vrh prve
 * stranice, bez ponovnog učitavanja. `canComment` je false za administratora.
 */
export function TrailComments({ trailId, canComment }) {
  const [page, setPage] = useState(1)
  // Komentari objavljeni sa ove stranice, dok se lista ne učita ponovo.
  const [added, setAdded] = useState([])

  const request = useCallback(
    (options) => getComments(trailId, { page, per_page: PER_PAGE }, options),
    [trailId, page],
  )
  const { data, error, loading, reload } = useApi(request)

  const handleCreated = (comment) => {
    setAdded((current) => [comment, ...current])
    if (page !== 1) setPage(1)
  }

  const changePage = (next) => {
    setAdded([])
    setPage(next)
  }

  const fresh = page === 1 ? added.filter((c) => !data?.items.some((item) => item.id === c.id)) : []
  const items = data ? [...fresh, ...data.items] : fresh
  const total = (data?.total ?? 0) + fresh.length

  return (
    <div className="grid gap-8">
      {canComment && <CommentForm trailId={trailId} onCreated={handleCreated} />}

      {error && <ErrorMessage error={error} title="Komentari nisu učitani" onRetry={reload} />}
      {!data && loading && <Loading label="Učitavanje komentara..." />}
      {(data || fresh.length > 0) && (
        <div
          aria-busy={loading}
          className={cn('grid gap-6 transition-opacity', loading && 'opacity-60')}
        >
          {total > 0 && (
            <p className="text-muted-foreground">
              {plural(total, 'komentar', 'komentara', 'komentara')}
            </p>
          )}
          {items.length > 0 ? (
            <ul className="grid gap-5">
              {items.map((comment) => (
                <li key={comment.id} className="animate-enter">
                  <Comment comment={comment} />
                </li>
              ))}
            </ul>
          ) : (
            data && (
              <EmptyState
                title="Još nema komentara"
                description={
                  canComment ? 'Budite prvi koji će napisati utisak o stazi.' : undefined
                }
              />
            )
          )}
          {data && (
            <Pagination
              page={data.page}
              perPage={data.per_page}
              total={data.total}
              onPageChange={changePage}
            />
          )}
        </div>
      )}
    </div>
  )
}

// Tekst se prikazuje kao običan tekst; React ga sam escape-uje, bez dangerouslySetInnerHTML.
function Comment({ comment }) {
  const { user } = comment
  const name = `${user.first_name} ${user.last_name}`

  return (
    <article className="rounded-2xl bg-muted p-5">
      <header className="flex items-center gap-3">
        <UserAvatar user={user} />
        <div className="min-w-0">
          <p className="truncate font-bold">{name}</p>
          <p className="text-sm text-muted-foreground">
            <time dateTime={comment.created_at}>{formatDate(comment.created_at)}</time>
          </p>
        </div>
      </header>
      <h3 className="mt-4 text-lg font-bold wrap-anywhere">{comment.title}</h3>
      <p className="mt-1 whitespace-pre-line wrap-anywhere">{comment.body}</p>
      {comment.image_url && (
        <a href={comment.image_url} target="_blank" rel="noreferrer" className="mt-4 block w-fit">
          <img
            src={comment.image_url}
            alt={`Slika uz komentar: ${comment.title}`}
            loading="lazy"
            className="max-h-80 rounded-lg bg-background object-cover"
          />
        </a>
      )}
    </article>
  )
}
