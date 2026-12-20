import { DIFFICULTIES, SORTS, TRAIL_TYPES } from './options'

export const PER_PAGE = 12

const oneOf = (options, value) =>
  options.some((option) => option.value === value) ? value : undefined

const positive = (value) => (/^[1-9]\d{0,8}$/.test(value ?? '') ? Number(value) : undefined)

/**
 * Filteri iz adrese. Neispravne vrednosti se zanemaruju, da ručno izmenjen link
 * ne bi vratio grešku. Nazivi su isti kao u API-ju.
 */
export function readFilters(searchParams) {
  return {
    q: searchParams.get('q')?.trim() || undefined,
    massif_id: positive(searchParams.get('massif_id')),
    difficulty: oneOf(DIFFICULTIES, searchParams.get('difficulty')),
    type: oneOf(TRAIL_TYPES, searchParams.get('type')),
    author_id: positive(searchParams.get('author_id')),
    sort: oneOf(SORTS, searchParams.get('sort')) ?? 'newest',
    page: positive(searchParams.get('page')) ?? 1,
  }
}

/** Parametri za adresu. Prazne i podrazumevane vrednosti se ne upisuju. */
export function writeFilters(filters) {
  const entries = Object.entries(filters).filter(
    ([name, value]) =>
      value && !(name === 'page' && value === 1) && !(name === 'sort' && value === 'newest'),
  )
  return Object.fromEntries(entries.map(([name, value]) => [name, String(value)]))
}

export const hasFilters = ({ q, massif_id, difficulty, type, author_id }) =>
  Boolean(q || massif_id || difficulty || type || author_id)
