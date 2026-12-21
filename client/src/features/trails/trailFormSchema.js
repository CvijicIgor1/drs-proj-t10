import { z } from 'zod'

// Pravila prate server (TrailInputSchema u engine/app/schemas/trail.py i docs/api.md).

export const MAX_STEPS = 50
export const MAX_EQUIPMENT = 50
export const EQUIPMENT_MAX_LENGTH = 100
const MAX_DURATION_MIN = 14 * 24 * 60

const REQUIRED = 'Polje je obavezno.'

const text = (max) =>
  z.string().trim().min(1, REQUIRED).max(max, `Najviše ${max} karaktera.`)

const choice = (message) => z.string().min(1, message)

/** Broj iz tekstualnog polja. Prihvata i decimalni zarez: „14,5“. */
function number({ integer = false, min, max, above = false, message }) {
  return z
    .string()
    .trim()
    .min(1, REQUIRED)
    .regex(
      integer ? /^-?\d+$/ : /^-?\d+([.,]\d+)?$/,
      integer ? 'Unesite ceo broj.' : 'Unesite broj, npr. 14,5.',
    )
    .transform((value) => Number(value.replace(',', '.')))
    .refine((value) => (above ? value > min : value >= min) && value <= max, message)
}

const optionalWhole = (max, message) =>
  z
    .string()
    .trim()
    .regex(/^\d*$/, 'Unesite ceo broj.')
    .transform((value) => (value ? Number(value) : 0))
    .refine((value) => value <= max, message)

const step = z.object({
  title: text(200),
  description: text(2000),
})

export function trailSchema({ imageRequired }) {
  return z
    .object({
      name: text(200),
      massif_id: choice('Izaberite masiv.'),
      trail_type: choice('Izaberite tip staze.'),
      difficulty: choice('Izaberite težinu.'),
      length_km: number({
        min: 0,
        above: true,
        max: 9999.99,
        message: 'Dužina mora biti veća od 0 i najviše 9999,99 km.',
      }),
      elevation_gain_m: number({
        integer: true,
        min: 0,
        max: 20000,
        message: 'Uspon mora biti od 0 do 20000 m.',
      }),
      peak_elevation_m: number({
        integer: true,
        min: 0,
        max: 9000,
        message: 'Visina mora biti od 0 do 9000 m.',
      }),
      peak_lat: number({ min: -90, max: 90, message: 'Širina mora biti od -90 do 90.' }),
      peak_lon: number({ min: -180, max: 180, message: 'Dužina mora biti od -180 do 180.' }),
      duration_hours: optionalWhole(14 * 24, 'Najviše 336 sati (14 dana).'),
      duration_minutes: optionalWhole(59, 'Minuti su od 0 do 59.'),
      seasons: z.array(z.string()).min(1, 'Izaberite bar jednu sezonu.'),
      start_time_of_day: choice('Izaberite vreme polaska.'),
      group_size_min: number({
        integer: true,
        min: 1,
        max: 500,
        message: 'Grupa mora imati od 1 do 500 osoba.',
      }),
      group_size_max: number({
        integer: true,
        min: 1,
        max: 500,
        message: 'Grupa mora imati od 1 do 500 osoba.',
      }),
      equipment: z.array(z.string()).max(MAX_EQUIPMENT, `Najviše ${MAX_EQUIPMENT} stavki.`),
      steps: z
        .array(step)
        .min(1, 'Dodajte bar jednu deonicu.')
        .max(MAX_STEPS, `Najviše ${MAX_STEPS} deonica.`),
      is_marked: z.boolean(),
      has_water_source: z.boolean(),
      has_mountain_hut: z.boolean(),
      is_kid_friendly: z.boolean(),
      pets_allowed: z.boolean(),
      image: z.instanceof(File).nullable(),
    })
    .superRefine((values, context) => {
      const duration = values.duration_hours * 60 + values.duration_minutes
      if (duration < 1 || duration > MAX_DURATION_MIN) {
        context.addIssue({
          code: 'custom',
          path: ['duration_hours'],
          message: 'Trajanje mora biti veće od 0 i najviše 14 dana.',
        })
      }
      if (values.group_size_min > values.group_size_max) {
        context.addIssue({
          code: 'custom',
          path: ['group_size_max'],
          message: 'Grupa „od“ ne sme biti veća od „do“.',
        })
      }
      if (imageRequired && !values.image) {
        context.addIssue({ code: 'custom', path: ['image'], message: 'Izaberite sliku staze.' })
      }
    })
}

export const EMPTY_STEP = { title: '', description: '' }

export const EMPTY_TRAIL = {
  name: '',
  massif_id: '',
  trail_type: '',
  difficulty: '',
  length_km: '',
  elevation_gain_m: '',
  peak_elevation_m: '',
  peak_lat: '',
  peak_lon: '',
  duration_hours: '',
  duration_minutes: '',
  seasons: [],
  start_time_of_day: '',
  group_size_min: '',
  group_size_max: '',
  equipment: [],
  steps: [EMPTY_STEP],
  is_marked: false,
  has_water_source: false,
  has_mountain_hut: false,
  is_kid_friendly: false,
  pets_allowed: false,
  image: null,
}

const asText = (value) => (value === null || value === undefined ? '' : String(value))

/** Postojeća staza kao vrednosti forme (sva polja su tekst, kao u inputima). */
export function toFormValues(trail) {
  return {
    name: trail.name,
    massif_id: String(trail.massif.id),
    trail_type: trail.trail_type,
    difficulty: trail.difficulty,
    length_km: asText(trail.length_km).replace('.', ','),
    elevation_gain_m: asText(trail.elevation_gain_m),
    peak_elevation_m: asText(trail.peak_elevation_m),
    peak_lat: asText(trail.peak_lat),
    peak_lon: asText(trail.peak_lon),
    duration_hours: String(Math.floor(trail.duration_min / 60)),
    duration_minutes: String(trail.duration_min % 60),
    seasons: trail.seasons,
    start_time_of_day: trail.start_time_of_day,
    group_size_min: asText(trail.group_size_min),
    group_size_max: asText(trail.group_size_max),
    equipment: trail.equipment,
    steps: trail.steps.map(({ title, description }) => ({ title, description })),
    is_marked: trail.is_marked,
    has_water_source: trail.has_water_source,
    has_mountain_hut: trail.has_mountain_hut,
    is_kid_friendly: trail.is_kid_friendly,
    pets_allowed: trail.pets_allowed,
    image: null,
  }
}

/** Proverene vrednosti forme kao telo zahteva. Slika ide posebno. */
export function toPayload(values) {
  const payload = { ...values, massif_id: Number(values.massif_id) }
  payload.duration_min = values.duration_hours * 60 + values.duration_minutes
  delete payload.duration_hours
  delete payload.duration_minutes
  delete payload.image
  return payload
}

// Server zove polje drugačije nego forma.
const SERVER_NAMES = { duration_min: 'duration_hours' }

/**
 * Greške sa servera (`fields`) kao lista [naziv polja u formi, poruka].
 * Deonice dolaze kao { "0": { "title": "..." } } ili kao lista.
 */
export function serverFieldErrors(fields = {}) {
  const result = []
  for (const [name, message] of Object.entries(fields)) {
    if (name === 'steps' && message && typeof message === 'object') {
      for (const [index, stepErrors] of Object.entries(message)) {
        for (const [field, text] of Object.entries(stepErrors ?? {})) {
          if (typeof text === 'string') result.push([`steps.${index}.${field}`, text])
        }
      }
    } else if (typeof message === 'string') {
      result.push([SERVER_NAMES[name] ?? name, message])
    } else if (message && typeof message === 'object') {
      // npr. jedna stavka opreme: { "3": "Najviše 100 karaktera." }
      result.push([name, Object.values(message).flat().join(' ')])
    }
  }
  return result
}
