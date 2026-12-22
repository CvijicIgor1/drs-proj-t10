import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { changePassword } from '@/api/users'
import { ErrorMessage } from '@/components/ErrorMessage'
import { TextField } from '@/components/FormField'
import { Button } from '@/components/ui/button'
import { applyServerErrors } from '@/features/auth/forms'
import { PASSWORD_FIELDS, passwordChangeSchema } from '@/features/auth/schemas'

/** Promena lozinke traži trenutnu lozinku i potvrdu nove. */
export function PasswordForm() {
  const [failure, setFailure] = useState(null)
  const {
    register,
    handleSubmit,
    reset,
    setError,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(passwordChangeSchema),
    defaultValues: { current_password: '', new_password: '', confirm_password: '' },
  })

  const onSubmit = handleSubmit(async ({ current_password, new_password }) => {
    setFailure(null)
    try {
      await changePassword({ current_password, new_password })
      reset()
      toast.success('Lozinka je promenjena.')
    } catch (error) {
      // Pogrešna trenutna lozinka je 422 sa greškom pored polja (ne 401, pa nema odjave).
      if (!applyServerErrors(error, setError, PASSWORD_FIELDS)) setFailure(error)
    }
  })

  return (
    <form noValidate onSubmit={onSubmit} className="grid max-w-130 gap-4">
      {failure && <ErrorMessage error={failure} title="Lozinka nije promenjena" />}
      <TextField
        label="Trenutna lozinka"
        type="password"
        autoComplete="current-password"
        error={errors.current_password?.message}
        {...register('current_password')}
      />
      <TextField
        label="Nova lozinka"
        type="password"
        autoComplete="new-password"
        hint="Najmanje 8 karaktera."
        error={errors.new_password?.message}
        {...register('new_password')}
      />
      <TextField
        label="Potvrda nove lozinke"
        type="password"
        autoComplete="new-password"
        error={errors.confirm_password?.message}
        {...register('confirm_password')}
      />
      <div>
        <Button type="submit" size="lg" loading={isSubmitting}>
          Promeni lozinku
        </Button>
      </div>
    </form>
  )
}