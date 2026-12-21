import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { registerUser } from '@/api/auth'
import { ErrorMessage } from '@/components/ErrorMessage'
import { SelectField, TextField } from '@/components/FormField'
import { Button } from '@/components/ui/button'
import { AuthScene } from '@/features/auth/AuthScene'
import { applyServerErrors } from '@/features/auth/forms'
import { REGISTER_FIELDS, registerSchema } from '@/features/auth/schemas'
import { useAuth } from '@/features/auth/useAuth'

const GENDERS = [
  { value: 'muski', label: 'Muški' },
  { value: 'zenski', label: 'Ženski' },
  { value: 'drugo', label: 'Drugo' },
]

export function RegisterPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [failure, setFailure] = useState(null)
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      first_name: '',
      last_name: '',
      email: '',
      birth_date: '',
      gender: '',
      country: '',
      street: '',
      street_number: '',
      password: '',
      confirm_password: '',
    },
  })

  const onSubmit = handleSubmit(async (values) => {
    setFailure(null)
    const payload = { ...values }
    delete payload.confirm_password

    try {
      await registerUser(payload)
    } catch (error) {
      // Poruke servera (npr. zauzet imejl) idu pored polja, ostalo iznad forme.
      if (!applyServerErrors(error, setError, REGISTER_FIELDS)) setFailure(error)
      return
    }

    try {
      await login({ email: payload.email, password: payload.password })
      toast.success('Nalog je napravljen. Dobro došli!')
    } catch {
      toast.info('Nalog je napravljen. Prijavite se.')
      navigate('/prijava', { replace: true })
    }
  })

  return (
    <AuthScene title="Napravi nalog">
      <form noValidate onSubmit={onSubmit} className="grid gap-4">
        {failure && <ErrorMessage error={failure} title="Registracija nije uspela" />}
        <div className="grid gap-4 sm:grid-cols-2">
          <TextField
            label="Ime"
            autoComplete="given-name"
            error={errors.first_name?.message}
            {...register('first_name')}
          />
          <TextField
            label="Prezime"
            autoComplete="family-name"
            error={errors.last_name?.message}
            {...register('last_name')}
          />
        </div>
        <TextField
          label="Imejl"
          type="email"
          autoComplete="email"
          error={errors.email?.message}
          {...register('email')}
        />
        <div className="grid gap-4 sm:grid-cols-2">
          <TextField
            label="Datum rođenja"
            type="date"
            autoComplete="bday"
            error={errors.birth_date?.message}
            {...register('birth_date')}
          />
          <SelectField
            label="Pol"
            placeholder="Izaberite"
            options={GENDERS}
            error={errors.gender?.message}
            {...register('gender')}
          />
        </div>
        <TextField
          label="Država"
          autoComplete="country-name"
          error={errors.country?.message}
          {...register('country')}
        />
        <div className="grid gap-4 sm:grid-cols-[1fr_120px]">
          <TextField
            label="Ulica"
            autoComplete="address-line1"
            error={errors.street?.message}
            {...register('street')}
          />
          <TextField
            label="Broj"
            error={errors.street_number?.message}
            {...register('street_number')}
          />
        </div>
        <TextField
          label="Lozinka"
          type="password"
          autoComplete="new-password"
          hint="Najmanje 8 karaktera."
          error={errors.password?.message}
          {...register('password')}
        />
        <TextField
          label="Potvrda lozinke"
          type="password"
          autoComplete="new-password"
          error={errors.confirm_password?.message}
          {...register('confirm_password')}
        />
        <Button type="submit" size="lg" className="w-full" loading={isSubmitting}>
          Registruj se
        </Button>
      </form>
      <p className="mt-5 text-center text-muted-foreground">
        Već imate nalog?{' '}
        <Link
          to="/prijava"
          viewTransition
          className="font-bold text-primary underline underline-offset-4"
        >
          Prijavi se
        </Link>
      </p>
    </AuthScene>
  )
}