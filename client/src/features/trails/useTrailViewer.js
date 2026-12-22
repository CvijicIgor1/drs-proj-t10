import { useCallback } from 'react'
import { rateTrail, setFavorite, setFollowing } from '@/api/trails'
import { useOptimisticState } from '@/hooks/useOptimisticState'

// Prosek posle nove ocene, dok ne stigne tačan sa servera.
function estimateRating({ rating, rating_avg: average, rating_count: count }, value) {
  const nextCount = rating === null ? count + 1 : count
  const sum = (average ?? 0) * count - (rating ?? 0) + value
  return { rating: value, rating_avg: sum / nextCount, rating_count: nextCount }
}

/**
 * Ocena, omiljene i praćenje prijavljenog korisnika za jednu stazu. Promene se
 * vide odmah, a ako zahtev ne uspe, stanje se vraća (useOptimisticState).
 */
export function useTrailViewer(trail) {
  const { id, viewer } = trail

  const [rating, setRating] = useOptimisticState(
    { rating: viewer.rating, rating_avg: trail.rating_avg, rating_count: trail.rating_count },
    'Ocena nije sačuvana.',
  )
  const [favorite, setFavoriteState] = useOptimisticState(
    { is_favorite: viewer.is_favorite, favorites_count: trail.favorites_count },
    'Omiljene staze nisu izmenjene.',
  )
  const [following, setFollowingState] = useOptimisticState(
    viewer.is_following,
    'Praćenje nije izmenjeno.',
  )

  const rate = useCallback(
    (value) => setRating(estimateRating(rating, value), () => rateTrail(id, value)),
    [id, rating, setRating],
  )

  const toggleFavorite = useCallback(() => {
    const on = !favorite.is_favorite
    const next = { is_favorite: on, favorites_count: favorite.favorites_count + (on ? 1 : -1) }
    return setFavoriteState(next, () => setFavorite(id, on))
  }, [id, favorite, setFavoriteState])

  const toggleFollowing = useCallback(() => {
    const on = !following
    return setFollowingState(on, async () => (await setFollowing(id, on)).is_following)
  }, [id, following, setFollowingState])

  return { rating, rate, favorite, toggleFavorite, following, toggleFollowing }
}
