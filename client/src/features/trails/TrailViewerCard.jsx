import { cn } from 'cn'
import { Bell, BellRing, Heart } from 'lucide-react'
import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { RatingInput } from './RatingInput'

/**
 * Bela kartica pored deonica: omiljene, praćenje i ocena. Administrator je ne
 * vidi. Vlasnik staze vidi omiljene i praćenje, ali ne ocenjuje svoju stazu.
 */
export function TrailViewerCard({ viewer, isOwner }) {
  const { rating, rate, favorite, toggleFavorite, following, toggleFollowing } = viewer
  const [favoriteTaps, setFavoriteTaps] = useState(0)
  const [followTaps, setFollowTaps] = useState(0)
  const isFavorite = favorite.is_favorite

  return (
    <section aria-label="Vaše radnje" className="grid gap-4 rounded-2xl bg-card p-6 shadow-float">
      <Button
        variant={isFavorite ? 'outline' : 'default'}
        aria-pressed={isFavorite}
        onClick={() => {
          setFavoriteTaps((count) => count + 1)
          toggleFavorite()
        }}
      >
        <Heart
          key={favoriteTaps}
          aria-hidden="true"
          className={cn(isFavorite && 'fill-accent text-star', favoriteTaps > 0 && 'animate-tap')}
        />
        {isFavorite ? 'U omiljenima' : 'Dodaj u omiljene'}
      </Button>

      <div className="grid gap-2">
        <Button
          variant="outline"
          aria-pressed={following}
          aria-describedby="pracenje-opis"
          className={cn('group', following && 'border-primary bg-secondary')}
          onClick={() => {
            setFollowTaps((count) => count + 1)
            toggleFollowing()
          }}
        >
          {following ? (
            <BellRing
              key={followTaps}
              aria-hidden="true"
              className={cn(followTaps > 0 && 'animate-ring')}
            />
          ) : (
            <Bell key={followTaps} aria-hidden="true" className="group-hover:animate-ring" />
          )}
          {following ? 'Pratite stazu' : 'Prati stazu'}
        </Button>
        <p id="pracenje-opis" className="text-sm text-muted-foreground">
          Praćenje šalje obaveštenja o novim prelascima i upozorenja o nevremenu.
        </p>
      </div>

      <div className="border-t border-border pt-4">
        {isOwner ? (
          <p className="text-center text-sm text-muted-foreground">
            Ovo je vaša staza, pa je ne možete oceniti.
          </p>
        ) : (
          <RatingInput value={rating.rating} onChange={rate} />
        )}
      </div>
    </section>
  )
}
