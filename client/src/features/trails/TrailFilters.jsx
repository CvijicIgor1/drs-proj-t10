import { X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { getMassifs } from '@/api/trails'
import { SelectField, TextField } from '@/components/FormField'
import { Button } from '@/components/ui/button'
import { useApi } from '@/hooks/useApi'
import { hasFilters } from './filters'
import { DIFFICULTIES, SORTS, TRAIL_TYPES } from './options'

const SEARCH_DELAY_MS = 400

const ALL_TYPES = { value: undefined, label: 'Sve' }

/** Svaki izbor važi odmah, a tekst kad se na kratko prestane sa kucanjem. */
export function TrailFilters({ filters, onChange, onReset }) {
  const massifs = useApi(getMassifs)
  const query = filters.q ?? ''
  const [text, setText] = useState(query)
  const [sent, setSent] = useState(query)
  const [shown, setShown] = useState(query)

  // Adresu je promenilo nešto drugo (dugme „nazad“), pa polje prati nju.
  if (query !== shown) {
    setShown(query)
    if (query !== sent) {
      setText(query)
      setSent(query)
    }
  }

  // Uz svaki izbor važi i tekst koji je upisan, a još nije poslat.
  const apply = (changes, options) => {
    const q = text.trim()
    setSent(q)
    onChange({ q, ...changes }, options)
  }

  useEffect(() => {
    const q = text.trim()
    if (q === sent) return undefined
    const timer = setTimeout(() => {
      setSent(q)
      // Dok se tekst dopunjava, „nazad“ ne treba da vraća slovo po slovo.
      onChange({ q }, { replace: query !== '' })
    }, SEARCH_DELAY_MS)
    return () => clearTimeout(timer)
  }, [text, sent, query, onChange])

  const handleSubmit = (event) => {
    event.preventDefault()
    if (text.trim() !== sent) apply()
  }

  const handleSelect = ({ currentTarget: { name, value } }) => apply({ [name]: value })

  const handleReset = () => {
    setText('')
    setSent('')
    onReset()
  }

  return (
    <div className="grid grid-cols-1 gap-6">
      <form
        role="search"
        onSubmit={handleSubmit}
        className="grid gap-4 rounded-2xl bg-card p-5 shadow-float sm:grid-cols-2 lg:grid-cols-[1.6fr_1fr_1fr_1fr]"
      >
        <TextField
          type="search"
          label="Pretraga"
          name="q"
          placeholder="Naziv staze"
          maxLength={200}
          autoComplete="off"
          value={text}
          onChange={(event) => setText(event.target.value)}
        />
        <SelectField
          label="Masiv"
          name="massif_id"
          placeholder={massifs.error ? 'Nije dostupno' : 'Svi masivi'}
          options={(massifs.data ?? []).map(({ id, name }) => ({ value: id, label: name }))}
          value={filters.massif_id ?? ''}
          onChange={handleSelect}
        />
        <SelectField
          label="Težina"
          name="difficulty"
          placeholder="Sve težine"
          options={DIFFICULTIES}
          value={filters.difficulty ?? ''}
          onChange={handleSelect}
        />
        <SelectField
          label="Redosled"
          name="sort"
          options={SORTS}
          value={filters.sort}
          onChange={handleSelect}
        />
      </form>

      <div className="flex flex-wrap items-center gap-2.5">
        <div role="group" aria-label="Tip staze" className="flex flex-wrap gap-2.5">
          {[ALL_TYPES, ...TRAIL_TYPES].map(({ value, label }) => (
            <button
              key={label}
              type="button"
              aria-pressed={filters.type === value}
              onClick={() => apply({ type: value })}
              className="min-h-11 cursor-pointer rounded-full border border-border bg-card px-5 font-semibold transition-colors hover:border-primary hover:text-primary aria-pressed:border-primary aria-pressed:bg-primary aria-pressed:text-primary-foreground"
            >
              {label}
            </button>
          ))}
        </div>
        {hasFilters(filters) && (
          <Button variant="ghost" className="h-11 lg:ml-auto" onClick={handleReset}>
            <X aria-hidden="true" />
            Poništi filtere
          </Button>
        )}
      </div>
    </div>
  )
}
