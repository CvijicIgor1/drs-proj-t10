import { zodResolver } from '@hookform/resolvers/zod'
import { useEffect, useRef, useState } from 'react'
import { Controller, useForm } from 'react-hook-form'
import { Link, useBlocker } from 'react-router-dom'
import { getMassifs } from '@/api/trails'
import { ErrorMessage } from '@/components/ErrorMessage'
import { SelectField, TextField } from '@/components/FormField'
import { ImagePicker } from '@/components/ImagePicker'
import { Modal } from '@/components/Modal'
import { Button } from '@/components/ui/button'
import { useApi } from '@/hooks/useApi'
import { DIFFICULTIES, FLAGS, SEASONS, TIMES_OF_DAY, TRAIL_TYPES } from './options'
import { serverFieldErrors, toPayload, trailSchema } from './trailFormSchema'
import {
  ChoiceChips,
  EquipmentField,
  FlagCheckboxes,
  FormSection,
  StepsField,
} from './TrailFormParts'

const FLAG_LABELS = FLAGS.map(({ name, yes }) => ({ name, label: yes }))

/**
 * Forma za novu stazu i za izmenu. `onSave(payload, image)` vraća sačuvanu stazu,
 * a `onSaved(trail)` se poziva posle uspeha. Za izmenu se daju `defaultValues` i
 * `currentImageUrl`.
 */
export function TrailForm({ defaultValues, currentImageUrl, onSave, onSaved, cancelTo, submitLabel }) {
  const massifs = useApi(getMassifs)
  const [failure, setFailure] = useState(null)
  const formRef = useRef(null)
  const saving = useRef(false)
  const saved = useRef(false)

  const {
    control,
    register,
    handleSubmit,
    setError,
    formState: { errors, isDirty, isSubmitting, submitCount },
  } = useForm({
    resolver: zodResolver(trailSchema({ imageRequired: !currentImageUrl })),
    defaultValues,
    shouldFocusError: false,
  })

  // Posle neuspešnog slanja ide se na prvo neispravno polje, redom kako su u formi.
  // submitCount se menja tek kad su greške već prikazane.
  useEffect(() => {
    if (!submitCount) return
    const invalid = formRef.current?.querySelector('[aria-invalid="true"], [data-invalid="true"]')
    if (!invalid) return
    invalid.scrollIntoView({ block: 'center', behavior: 'smooth' })
    const target = invalid.matches('input, select, textarea, button')
      ? invalid
      : invalid.querySelector('input, select, textarea, button')
    target?.focus({ preventScroll: true })
  }, [submitCount])

  // Upozorenje pre napuštanja stranice sa nesačuvanim izmenama.
  const blocker = useBlocker(
    ({ currentLocation, nextLocation }) =>
      isDirty && !saved.current && currentLocation.pathname !== nextLocation.pathname,
  )
  useEffect(() => {
    if (!isDirty) return undefined
    const warn = (event) => {
      if (saved.current) return
      event.preventDefault()
      event.returnValue = ''
    }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [isDirty])

  const save = async (values) => {
    // Drugi klik dok traje čuvanje ne šalje stazu ponovo.
    if (saving.current) return
    saving.current = true
    setFailure(null)
    try {
      const trail = await onSave(toPayload(values), values.image)
      saved.current = true
      onSaved(trail)
    } catch (error) {
      saving.current = false
      const fieldErrors = serverFieldErrors(error.fields)
      for (const [name, message] of fieldErrors) setError(name, { type: 'server', message })
      if (error.status === 413) {
        setError('image', { type: 'server', message: 'Slika može imati najviše 5 MB.' })
      }
      if (fieldErrors.length === 0 && error.status !== 413) setFailure(error)
    }
  }

  const onSubmit = (event) => handleSubmit(save)(event)

  return (
    <form ref={formRef} noValidate onSubmit={onSubmit} className="grid max-w-130 grid-cols-1 gap-10">
      <FormSection title="Osnovno">
        <TextField
          label="Naziv staze"
          placeholder="npr. Uspon na Midžor sa Babinog zuba"
          maxLength={200}
          error={errors.name?.message}
          {...register('name')}
        />
        <SelectField
          label="Masiv"
          placeholder={massifs.error ? 'Masivi nisu učitani' : 'Izaberite masiv'}
          options={(massifs.data ?? []).map(({ id, name }) => ({ value: String(id), label: name }))}
          error={errors.massif_id?.message}
          disabled={!massifs.data}
          {...register('massif_id')}
        />
        {massifs.error && (
          <ErrorMessage error={massifs.error} title="Masivi nisu učitani" onRetry={massifs.reload} />
        )}
        <div className="grid gap-5 sm:grid-cols-2">
          <SelectField
            label="Tip staze"
            placeholder="Izaberite tip"
            options={TRAIL_TYPES}
            error={errors.trail_type?.message}
            {...register('trail_type')}
          />
          <SelectField
            label="Težina"
            placeholder="Izaberite težinu"
            options={DIFFICULTIES}
            error={errors.difficulty?.message}
            {...register('difficulty')}
          />
        </div>
      </FormSection>

      <FormSection title="Mere i koordinate">
        <div className="grid gap-5 sm:grid-cols-3">
          <TextField
            label="Dužina (km)"
            inputMode="decimal"
            placeholder="npr. 14,5"
            error={errors.length_km?.message}
            {...register('length_km')}
          />
          <TextField
            label="Uspon (m)"
            inputMode="numeric"
            placeholder="npr. 850"
            error={errors.elevation_gain_m?.message}
            {...register('elevation_gain_m')}
          />
          <TextField
            label="Najviša tačka (m)"
            inputMode="numeric"
            placeholder="npr. 2169"
            error={errors.peak_elevation_m?.message}
            {...register('peak_elevation_m')}
          />
        </div>
        <div className="grid gap-5 sm:grid-cols-2">
          <TextField
            label="Trajanje: sati"
            inputMode="numeric"
            placeholder="npr. 6"
            error={errors.duration_hours?.message}
            {...register('duration_hours')}
          />
          <TextField
            label="i minuta"
            inputMode="numeric"
            placeholder="npr. 30"
            error={errors.duration_minutes?.message}
            {...register('duration_minutes')}
          />
        </div>
        <div className="grid gap-5 sm:grid-cols-2">
          <TextField
            label="Geografska širina"
            inputMode="decimal"
            placeholder="npr. 43.3958"
            error={errors.peak_lat?.message}
            {...register('peak_lat')}
          />
          <TextField
            label="Geografska dužina"
            inputMode="decimal"
            placeholder="npr. 22.6767"
            error={errors.peak_lon?.message}
            {...register('peak_lon')}
          />
        </div>
        <p className="-mt-2 text-sm text-muted-foreground">
          Koordinate najviše tačke staze, npr. 43.3958 i 22.6767 za Midžor. Po njima se prikazuje
          vremenska prognoza.
        </p>
      </FormSection>

      <FormSection title="Preporuke">
        <Controller
          name="seasons"
          control={control}
          render={({ field }) => (
            <ChoiceChips
              label="Sezona"
              options={SEASONS}
              value={field.value}
              onChange={field.onChange}
              error={errors.seasons?.message}
            />
          )}
        />
        <SelectField
          label="Polazak"
          placeholder="Izaberite vreme polaska"
          options={TIMES_OF_DAY}
          error={errors.start_time_of_day?.message}
          {...register('start_time_of_day')}
        />
        <div className="grid gap-5 sm:grid-cols-2">
          <TextField
            label="Grupa: najmanje osoba"
            inputMode="numeric"
            placeholder="npr. 1"
            error={errors.group_size_min?.message}
            {...register('group_size_min')}
          />
          <TextField
            label="Najviše osoba"
            inputMode="numeric"
            placeholder="npr. 10"
            error={errors.group_size_max?.message}
            {...register('group_size_max')}
          />
        </div>
      </FormSection>

      <FormSection title="Oprema">
        <Controller
          name="equipment"
          control={control}
          render={({ field }) => (
            <EquipmentField
              value={field.value}
              onChange={field.onChange}
              error={errors.equipment?.message}
            />
          )}
        />
      </FormSection>

      <FormSection title="Deonice" description="Redom, od polaska do cilja.">
        <StepsField control={control} register={register} errors={errors.steps} />
      </FormSection>

      <FormSection title="Slika i oznake">
        <Controller
          name="image"
          control={control}
          render={({ field }) => (
            <ImagePicker
              label="Fotografija staze"
              value={field.value}
              onChange={field.onChange}
              currentUrl={currentImageUrl}
              error={errors.image?.message}
              disabled={isSubmitting}
            />
          )}
        />
        <FlagCheckboxes flags={FLAG_LABELS} register={register} />
      </FormSection>

      <div className="grid gap-4 border-t border-border pt-8">
        {failure && <ErrorMessage error={failure} title="Staza nije sačuvana" />}
        <div className="flex flex-wrap gap-3">
          <Button type="submit" size="lg" loading={isSubmitting}>
            {submitLabel}
          </Button>
          <Button asChild variant="outline" size="lg">
            <Link to={cancelTo} viewTransition>
              Odustani
            </Link>
          </Button>
        </div>
      </div>

      <Modal
        open={blocker.state === 'blocked'}
        onClose={() => blocker.reset?.()}
        title="Napustiti stranicu?"
        description="Izmene koje niste sačuvali biće izgubljene."
        footer={
          <>
            <Button variant="outline" onClick={() => blocker.reset?.()}>
              Ostani
            </Button>
            <Button onClick={() => blocker.proceed?.()}>Napusti stranicu</Button>
          </>
        }
      />
    </form>
  )
}
