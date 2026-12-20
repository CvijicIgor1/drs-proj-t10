const LOCALE = 'sr-Latn-RS'

const decimal = new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 1 })
const integer = new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 0 })
const rating = new Intl.NumberFormat(LOCALE, {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
})
const date = new Intl.DateTimeFormat(LOCALE, { dateStyle: 'medium' })

/** 14.23 -> "14,2 km" */
export const formatKm = (value) => `${decimal.format(value)} km`

/** 1050 -> "1.050 m" */
export const formatMeters = (value) => `${integer.format(value)} m`

/** 4.67 -> "4,7" */
export const formatRating = (value) => rating.format(value)

export const formatDate = (value) => date.format(new Date(value))

/** 275 -> "4 h 35 min" */
export function formatDuration(minutes) {
  const total = Math.round(minutes)
  const hours = Math.floor(total / 60)
  const rest = total % 60
  return [hours > 0 && `${hours} h`, (rest > 0 || hours === 0) && `${rest} min`]
    .filter(Boolean)
    .join(' ')
}

/** plural(3, 'ocena', 'ocene', 'ocena') -> "3 ocene" */
export function plural(count, one, few, many) {
  const tens = count % 100
  const ones = count % 10
  let word = many
  if (tens < 11 || tens > 14) {
    if (ones === 1) word = one
    else if (ones >= 2 && ones <= 4) word = few
  }
  return `${integer.format(count)} ${word}`
}
