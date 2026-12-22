import { z } from 'zod'

const text = (max, required) =>
  z.string().trim().min(1, required).max(max, `Najviše ${max} karaktera.`)

const today = () => new Date().toISOString().slice(0, 10)

const email = z.string().trim().min(1, 'Unesite imejl.').pipe(z.email('Neispravan format imejla.'))

// Pravila prate server (docs/api.md): lozinka najmanje 8 karaktera i najviše 72 bajta.
const passwordRule = z
  .string()
  .min(8, 'Lozinka mora imati najmanje 8 karaktera.')
  .refine(
    (value) => new TextEncoder().encode(value).length <= 72,
    'Lozinka je predugačka (najviše 72 bajta).',
  )

export const loginSchema = z.object({
  email,
  password: z.string().min(1, 'Unesite lozinku.'),
})

// Polja profila su ista pri registraciji i pri izmeni.
const profileShape = {
  first_name: text(80, 'Unesite ime.'),
  last_name: text(80, 'Unesite prezime.'),
  email,
  birth_date: z
    .string()
    .min(1, 'Unesite datum rođenja.')
    .refine((value) => value < today(), 'Datum rođenja mora biti u prošlosti.'),
  gender: z.enum(['muski', 'zenski', 'drugo'], { error: 'Izaberite pol.' }),
  country: text(80, 'Unesite državu.'),
  street: text(120, 'Unesite ulicu.'),
  street_number: text(20, 'Unesite broj.'),
}

export const PROFILE_FIELDS = Object.keys(profileShape)
export const REGISTER_FIELDS = [...PROFILE_FIELDS, 'password']

export const profileSchema = z.object(profileShape)

export const registerSchema = z
  .object({
    ...profileShape,
    password: passwordRule,
    confirm_password: z.string().min(1, 'Potvrdite lozinku.'),
  })
  .refine((data) => data.password === data.confirm_password, {
    path: ['confirm_password'],
    error: 'Lozinke se ne poklapaju.',
  })

export const PASSWORD_FIELDS = ['current_password', 'new_password']

export const passwordChangeSchema = z
  .object({
    current_password: z.string().min(1, 'Unesite trenutnu lozinku.'),
    new_password: passwordRule,
    confirm_password: z.string().min(1, 'Potvrdite novu lozinku.'),
  })
  .refine((data) => data.new_password === data.confirm_password, {
    path: ['confirm_password'],
    error: 'Lozinke se ne poklapaju.',
  })