// Vrednosti prate enum-e u engine/app/models/enums.py.

export const TRAIL_TYPES = [
  { value: 'uspon_na_vrh', label: 'Uspon na vrh' },
  { value: 'grebenska', label: 'Grebenska' },
  { value: 'uz_reku', label: 'Uz reku' },
  { value: 'kruzna', label: 'Kružna' },
  { value: 'jednosmerna', label: 'Jednosmerna' },
  { value: 'ostalo', label: 'Ostalo' },
]

export const DIFFICULTIES = [
  { value: 'laka', label: 'Laka' },
  { value: 'srednja', label: 'Srednja' },
  { value: 'zahtevna', label: 'Zahtevna' },
]

export const SEASONS = [
  { value: 'prolece', label: 'Proleće' },
  { value: 'leto', label: 'Leto' },
  { value: 'jesen', label: 'Jesen' },
  { value: 'zima', label: 'Zima' },
]

export const TIMES_OF_DAY = [
  { value: 'rano_jutro', label: 'Rano jutro' },
  { value: 'prepodne', label: 'Prepodne' },
  { value: 'popodne', label: 'Popodne' },
  { value: 'vece', label: 'Veče' },
]

export const SORTS = [
  { value: 'newest', label: 'Najnovije' },
  { value: 'name', label: 'Po nazivu' },
  { value: 'length', label: 'Po dužini' },
]

// Oznake staze: tekst kad je oznaka uključena i kad nije.
export const FLAGS = [
  { name: 'is_marked', yes: 'Staza je markirana', no: 'Staza nije markirana' },
  { name: 'has_water_source', yes: 'Ima izvor vode', no: 'Nema izvora vode' },
  { name: 'has_mountain_hut', yes: 'Ima planinarski dom', no: 'Nema planinarski dom' },
  { name: 'is_kid_friendly', yes: 'Pogodna za decu', no: 'Nije pogodna za decu' },
  { name: 'pets_allowed', yes: 'Dozvoljeni ljubimci', no: 'Ljubimci nisu dozvoljeni' },
]

export const labelOf = (options, value) =>
  options.find((option) => option.value === value)?.label ?? value
