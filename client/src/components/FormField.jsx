import { useId } from 'react'
import { Field, FieldDescription, FieldError, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select'
import { Textarea } from '@/components/ui/textarea'

/** Zajednički okvir polja: naziv, kontrola, pomoć i poruka o grešci. */
function FieldFrame({ label, error, hint, children }) {
  const id = useId()
  const control = {
    id,
    'aria-invalid': error ? true : undefined,
    'aria-describedby': error ? `${id}-error` : hint ? `${id}-hint` : undefined,
  }

  return (
    <Field data-invalid={error ? true : undefined}>
      <FieldLabel htmlFor={id}>{label}</FieldLabel>
      {children(control)}
      {hint && !error && <FieldDescription id={`${id}-hint`}>{hint}</FieldDescription>}
      {error && <FieldError id={`${id}-error`}>{error}</FieldError>}
    </Field>
  )
}

/**
 * Tekstualno polje; sa `multiline` je textarea. Ostali props-i idu na samu
 * kontrolu: <TextField label="Imejl" error={...} {...register('email')} />
 */
export function TextField({ label, error, hint, multiline = false, ...rest }) {
  const Control = multiline ? Textarea : Input
  return (
    <FieldFrame label={label} error={error} hint={hint}>
      {(control) => <Control {...rest} {...control} />}
    </FieldFrame>
  )
}

/** options: [{ value, label }] */
export function SelectField({ label, error, hint, options, placeholder, ...rest }) {
  return (
    <FieldFrame label={label} error={error} hint={hint}>
      {(control) => (
        <NativeSelect {...rest} {...control}>
          {placeholder && <NativeSelectOption value="">{placeholder}</NativeSelectOption>}
          {options.map((option) => (
            <NativeSelectOption key={option.value} value={option.value}>
              {option.label}
            </NativeSelectOption>
          ))}
        </NativeSelect>
      )}
    </FieldFrame>
  )
}
