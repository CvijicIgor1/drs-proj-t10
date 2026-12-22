import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { updateProfile } from '@/api/users'
import { ErrorMessage } from '@/components/ErrorMessage'
import { SelectField, TextField } from '@/components/FormField'
import { Button } from '@/components/ui/button'
import { applyServerErrors } from '@/features/auth/forms'
import { GENDERS } from '@/features/auth/options'
import { PROFILE_FIELDS, profileSchema } from '@/features/auth/schemas'
import { useAuth } from '@/features/auth/useAuth'

const toFormValues = (user) =>
  Object.fromEntries(PROFILE_FIELDS.map((name) => [name, user[name] ?? '']))

/** Podaci o profilu. Forma se otvara popunjena, a dugme radi tek kad ima izmena. */
export function ProfileForm({ user }) {
  const { refreshUser } = useAuth()
  const [failure, setFailure] = useState(null)
  const {
    register,
    handleSubmit,
    reset,
    setError,
    formState: { errors, isDirty, isSubmitting },
  } = useForm({
    resolver: zodResolver(profileSchema),
    defaultValues: toFormValues(user),
  })

  const onSubmit = handleSubmit(async (values) => {
    setFailure(null)
    try {
      const updated = await updateProfile(values)
      reset(toFormValues(updated))
      // Ime i slika u zaglavlju se menjaju odmah. Podaci su već sačuvani, pa
      // neuspeh osvežavanja ne prikazuje grešku.
      await refreshUser().catch(() => null)
      toast.success('Podaci su sačuvani.')
    } catch (error) {
      if (!applyServerErrors(error, setError, PROFILE_FIELDS)) setFailure(error)
    }
  })

  return (
    <form noValidate onSubmit={onSubmit} className="grid max-w-130 gap-4">
      {failure && <ErrorMessage error={failure} title="Podaci nisu sačuvani" />}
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
      <div>
        <Button type="submit" size="lg" disabled={!isDirty} loading={isSubmitting}>
          Sačuvaj izmene
        </Button>
      </div>
    </form>
  )
}