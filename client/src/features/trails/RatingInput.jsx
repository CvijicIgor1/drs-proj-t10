import { cn } from 'cn'
import { Star } from 'lucide-react'
import { useId, useState } from 'react'

const VALUES = [1, 2, 3, 4, 5]

/**
 * Pet zvezdica kao grupa radio dugmadi, pa radi i sa tastature: Tab dolazi do
 * grupe, strelice menjaju ocenu. `value` je izabrana ocena ili null.
 */
export function RatingInput({ value, onChange, label = 'Vaša ocena' }) {
  const name = useId()
  const [hovered, setHovered] = useState(null)
  // Brojač klikova pokreće animaciju iznova i kad se izabere ista zvezdica.
  const [taps, setTaps] = useState(0)
  const shown = hovered ?? value ?? 0

  return (
    <fieldset className="grid justify-items-center gap-2">
      <legend className="mb-2 w-full text-center font-bold">{label}</legend>
      <div className="flex" onMouseLeave={() => setHovered(null)}>
        {VALUES.map((star) => (
          <span key={star} className="relative">
            <input
              type="radio"
              id={`${name}-${star}`}
              name={name}
              value={star}
              checked={value === star}
              onChange={() => {
                setTaps((count) => count + 1)
                onChange(star)
              }}
              className="peer sr-only"
            />
            <label
              htmlFor={`${name}-${star}`}
              onMouseEnter={() => setHovered(star)}
              className="grid size-11 cursor-pointer place-items-center rounded-full peer-focus-visible:ring-3 peer-focus-visible:ring-ring/50"
            >
              <Star
                key={value === star ? taps : undefined}
                aria-hidden="true"
                className={cn(
                  'size-7 text-star transition-colors',
                  star <= shown ? 'fill-accent' : 'fill-transparent',
                  value === star && taps > 0 && 'animate-tap',
                )}
              />
              <span className="sr-only">{star} od 5</span>
            </label>
          </span>
        ))}
      </div>
      <p className="text-sm text-muted-foreground" aria-live="polite">
        {value ? `Ocenili ste stazu sa ${value} od 5.` : 'Još niste ocenili ovu stazu.'}
      </p>
    </fieldset>
  )
}
