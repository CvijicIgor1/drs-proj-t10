import { z } from 'zod'

const text = (max, required) =>
  z.string().trim().min(1, required).max(max, `Najviše ${max} karaktera.`)

const today = () => new Date().toISOString().slice(0, 10)

export const loginSchema = z.object({
  email: z.string().trim().min(1, 'Unesite imejl.').pipe(z.email('Neispravan format imejla.')),
  password: z.string().min(1, 'Unesite lozinku.'),
})

export const REGISTER_FIELDS = [
  'first_name',
  'last_name',
  'email',
  'birth_date',
  'gender',
  'country',
  'street',
  'street_number',
  'password',
]

// Pravila prate server (docs/api.md): lozinka najmanje 8 karaktera i najviše 72 bajta.
export const registerSchema = z
  .object({
    first_name: text(80, 'Unesite ime.'),
    last_name: text(80, 'Unesite prezime.'),
    email: z.string().trim().min(1, 'Unesite imejl.').pipe(z.email('Neispravan format imejla.')),
    birth_date: z
      .string()
      .min(1, 'Unesite datum rođenja.')
      .refine((value) => value < today(), 'Datum rođenja mora biti u prošlosti.'),
    gender: z.enum(['muski', 'zenski', 'drugo'], { error: 'Izaberite pol.' }),
    country: text(80, 'Unesite državu.'),
    street: text(120, 'Unesite ulicu.'),
    street_number: text(20, 'Unesite broj.'),
    password: z
      .string()
      .min(8, 'Lozinka mora imati najmanje 8 karaktera.')
      .refine(
        (value) => new TextEncoder().encode(value).length <= 72,
        'Lozinka je predugačka (najviše 72 bajta).',
      ),
    confirm_password: z.string().min(1, 'Potvrdite lozinku.'),
  })
  .refine((data) => data.password === data.confirm_password, {
    path: ['confirm_password'],
    error: 'Lozinke se ne poklapaju.',
  })