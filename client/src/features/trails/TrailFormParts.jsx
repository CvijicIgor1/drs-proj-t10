import { ArrowDown, ArrowUp, Plus, Trash2, X } from 'lucide-react'
import { useId, useState } from 'react'
import { useFieldArray } from 'react-hook-form'
import { TextField } from '@/components/FormField'
import { Button } from '@/components/ui/button'
import { Field, FieldError, FieldTitle } from '@/components/ui/field'
import { EMPTY_STEP, EQUIPMENT_MAX_LENGTH, MAX_EQUIPMENT, MAX_STEPS } from './trailFormSchema'

/** Celina forme sa naslovom. */
export function FormSection({ title, description, children }) {
  return (
    <section className="grid grid-cols-1 gap-5 border-t border-border pt-8 first:border-t-0 first:pt-0">
      <div>
        <h2 className="text-xl sm:text-2xl">{title}</h2>
        {description && <p className="mt-1.5 text-muted-foreground">{description}</p>}
      </div>
      {children}
    </section>
  )
}

/** Više izbora kao red dugmadi (npr. sezone). `value` je lista vrednosti. */
export function ChoiceChips({ label, options, value, onChange, error }) {
  const id = useId()
  const toggle = (option) =>
    onChange(value.includes(option) ? value.filter((item) => item !== option) : [...value, option])

  return (
    <Field data-invalid={error ? true : undefined}>
      <fieldset aria-describedby={error ? `${id}-error` : undefined}>
        <legend className="mb-2.5 font-bold">{label}</legend>
        <div className="flex flex-wrap gap-2.5">
          {options.map((option) => (
            <label
              key={option.value}
              className="inline-flex min-h-11 cursor-pointer items-center rounded-full border border-border bg-card px-5 font-semibold transition-colors select-none hover:border-primary has-checked:border-primary has-checked:bg-primary has-checked:text-primary-foreground has-focus-visible:outline-3 has-focus-visible:outline-offset-2 has-focus-visible:outline-ring"
            >
              <input
                type="checkbox"
                className="sr-only"
                checked={value.includes(option.value)}
                onChange={() => toggle(option.value)}
                aria-invalid={error ? true : undefined}
              />
              {option.label}
            </label>
          ))}
        </div>
      </fieldset>
      {error && <FieldError id={`${id}-error`}>{error}</FieldError>}
    </Field>
  )
}

/** Oznake staze kao kvadratići. `flags`: [{ name, label }]. */
export function FlagCheckboxes({ flags, register }) {
  return (
    <div className="grid gap-1 sm:grid-cols-2">
      {flags.map(({ name, label }) => (
        <label key={name} className="flex min-h-11 cursor-pointer items-center gap-3">
          <input type="checkbox" className="size-5 shrink-0 accent-primary" {...register(name)} />
          {label}
        </label>
      ))}
    </div>
  )
}

/** Oprema: polje za novu stavku i lista dodatih. `value` je lista tekstova. */
export function EquipmentField({ value, onChange, error }) {
  const id = useId()
  const [draft, setDraft] = useState('')
  const [problem, setProblem] = useState(null)

  const add = () => {
    const item = draft.trim()
    if (!item) return
    if (item.length > EQUIPMENT_MAX_LENGTH) {
      setProblem(`Najviše ${EQUIPMENT_MAX_LENGTH} karaktera.`)
    } else if (value.some((existing) => existing.toLowerCase() === item.toLowerCase())) {
      setProblem('Ova stavka je već na listi.')
    } else if (value.length >= MAX_EQUIPMENT) {
      setProblem(`Najviše ${MAX_EQUIPMENT} stavki.`)
    } else {
      onChange([...value, item])
      setDraft('')
      setProblem(null)
    }
  }

  const message = problem || error

  return (
    <Field data-invalid={message ? true : undefined}>
      <FieldTitle id={`${id}-label`} className="text-base font-bold">
        Oprema <span className="font-normal text-muted-foreground">(nije obavezno)</span>
      </FieldTitle>
      <div className="flex gap-2.5">
        <input
          aria-labelledby={`${id}-label`}
          aria-describedby={message ? `${id}-error` : undefined}
          aria-invalid={message ? true : undefined}
          value={draft}
          maxLength={EQUIPMENT_MAX_LENGTH + 1}
          placeholder="npr. štapovi"
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={(event) => {
            // Enter dodaje stavku umesto da šalje formu.
            if (event.key === 'Enter') {
              event.preventDefault()
              add()
            }
          }}
          className="h-12 min-w-0 flex-1 rounded-lg border border-input bg-background px-3.5 text-base outline-none placeholder:text-muted-foreground focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/60 aria-invalid:border-destructive"
        />
        <Button variant="outline" className="h-12" onClick={add}>
          <Plus aria-hidden="true" />
          Dodaj
        </Button>
      </div>
      {message && <FieldError id={`${id}-error`}>{message}</FieldError>}
      {value.length > 0 && (
        <ul className="flex flex-wrap gap-2.5">
          {value.map((item) => (
            <li
              key={item}
              className="flex min-h-11 items-center gap-1 rounded-full bg-muted py-1 pr-1 pl-4 font-medium wrap-anywhere"
            >
              {item}
              <button
                type="button"
                aria-label={`Ukloni: ${item}`}
                onClick={() => onChange(value.filter((existing) => existing !== item))}
                className="grid size-9 shrink-0 cursor-pointer place-items-center rounded-full hover:bg-border"
              >
                <X aria-hidden="true" className="size-4" />
              </button>
            </li>
          ))}
        </ul>
      )}
    </Field>
  )
}

/** Deonice: dodavanje, brisanje i promena redosleda. */
export function StepsField({ control, register, errors }) {
  const { fields, append, remove, move } = useFieldArray({ control, name: 'steps' })
  const rootError = errors?.root?.message ?? errors?.message

  return (
    <div className="grid gap-4">
      <ol className="grid gap-4">
        {fields.map((field, index) => {
          const stepErrors = errors?.[index]
          return (
            <li key={field.id} className="grid gap-4 rounded-2xl bg-muted p-4 sm:p-5">
              <div className="flex items-center justify-between gap-3">
                <span className="flex items-center gap-3 font-bold">
                  <span className="grid size-9 place-items-center rounded-full bg-primary text-sm text-primary-foreground">
                    {index + 1}
                  </span>
                  Deonica {index + 1}
                </span>
                <div className="flex gap-1">
                  <Button
                    variant="ghost"
                    size="icon"
                    aria-label={`Pomeri deonicu ${index + 1} gore`}
                    disabled={index === 0}
                    onClick={() => move(index, index - 1)}
                  >
                    <ArrowUp aria-hidden="true" />
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    aria-label={`Pomeri deonicu ${index + 1} dole`}
                    disabled={index === fields.length - 1}
                    onClick={() => move(index, index + 1)}
                  >
                    <ArrowDown aria-hidden="true" />
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    aria-label={`Obriši deonicu ${index + 1}`}
                    disabled={fields.length === 1}
                    onClick={() => remove(index)}
                  >
                    <Trash2 aria-hidden="true" />
                  </Button>
                </div>
              </div>
              <TextField
                label="Naziv deonice"
                placeholder="npr. Babin zub – Žarkova čuka"
                maxLength={200}
                error={stepErrors?.title?.message}
                {...register(`steps.${index}.title`)}
              />
              <TextField
                label="Opis"
                multiline
                rows={3}
                maxLength={2000}
                placeholder="Kuda staza vodi i na šta treba obratiti pažnju."
                error={stepErrors?.description?.message}
                {...register(`steps.${index}.description`)}
              />
            </li>
          )
        })}
      </ol>
      {rootError && <p className="font-medium text-destructive">{rootError}</p>}
      <Button
        variant="outline"
        className="w-fit"
        disabled={fields.length >= MAX_STEPS}
        onClick={() => append(EMPTY_STEP)}
      >
        <Plus aria-hidden="true" />
        Dodaj deonicu
      </Button>
    </div>
  )
}
