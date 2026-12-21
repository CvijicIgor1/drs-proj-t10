import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link } from 'react-router-dom'
import { ErrorMessage } from '@/components/ErrorMessage'
import { TextField } from '@/components/FormField'
import { Button } from '@/components/ui/button'
import { AuthScene } from '@/features/auth/AuthScene'
import { loginSchema } from '@/features/auth/schemas'
import { useAuth } from '@/features/auth/useAuth'

function describeFailure(error) {
  // Blokada posle tri pogrešne lozinke: prikazuje se preostalo vreme.
  if (error.code === 'too_many_requests' && error.retryAfter) {
    const minutes = Math.max(1, Math.ceil(error.retryAfter / 60))
    return {
      title: 'Prijava je privremeno blokirana',
      message: `Previše neuspešnih pokušaja. Pokušajte ponovo za ${minutes} ${minutes === 1 ? 'minut' : 'minuta'}.`,
    }
  }
  return { title: 'Prijava nije uspela', message: error.message }
}

export function LoginPage() {
  const { login } = useAuth()
  const [failure, setFailure] = useState(null)
  const {
    register,
    handleSubmit,
    resetField,
    setError,
    setFocus,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: '', password: '' },
  })

  // Posle uspeha GuestRoute sam vodi korisnika na stranicu koju je tražio.
  const onSubmit = handleSubmit(async (values) => {
    setFailure(null)
    try {
      await login(values)
    } catch (error) {
      setFailure(describeFailure(error))
      if (error.status === 401 || error.code === 'too_many_requests') {
        // Imejl ostaje u polju, a lozinka se unosi ponovo.
        resetField('password')
        setError('password', { type: 'server', message: 'Unesite lozinku ponovo.' })
        setFocus('password')
      }
    }
  })

  return (
    <AuthScene title="Dobro došli nazad">
      <form noValidate onSubmit={onSubmit} className="grid gap-4">
        {failure && (
          <ErrorMessage error={{ message: failure.message }} title={failure.title} />
        )}
        <TextField
          label="Imejl"
          type="email"
          autoComplete="email"
          error={errors.email?.message}
          {...register('email')}
        />
        <TextField
          label="Lozinka"
          type="password"
          autoComplete="current-password"
          error={errors.password?.message}
          {...register('password')}
        />
        <Button type="submit" size="lg" className="w-full" loading={isSubmitting}>
          Prijavi se
        </Button>
      </form>
      <p className="mt-5 text-center text-muted-foreground">
        Nemate nalog?{' '}
        <Link
          to="/registracija"
          viewTransition
          className="font-bold text-primary underline underline-offset-4"
        >
          Registruj se
        </Link>
      </p>
    </AuthScene>
  )
}