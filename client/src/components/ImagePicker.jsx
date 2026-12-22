import { Image } from 'lucide-react'
import { useEffect, useId, useRef, useState } from 'react'
import { Button } from '@/components/ui/button'
import { Field, FieldDescription, FieldError, FieldTitle } from '@/components/ui/field'
import { IMAGE_TYPES, validateImage } from '@/utils/image'

/**
 * Izbor slike sa pregledom. `value` je File ili null, a `currentUrl` slika
 * koja je već sačuvana na serveru. `error` je poruka sa servera ili iz forme.
 * Sa `compact` se prazno polje za pregled ne prikazuje dok slika nije izabrana.
 */
export function ImagePicker({
  label = 'Slika',
  value,
  onChange,
  currentUrl,
  error,
  disabled,
  compact = false,
}) {
  const id = useId()
  const inputRef = useRef(null)
  const previewRef = useRef(null)
  const selection = useRef(0)
  const [rejected, setRejected] = useState(null)

  useEffect(() => {
    if (!value) return undefined
    const url = URL.createObjectURL(value)
    previewRef.current.src = url
    return () => URL.revokeObjectURL(url)
  }, [value])

  const handleSelect = async (event) => {
    const [file] = event.target.files
    // Bez ovoga ponovni izbor istog fajla ne bi javio promenu.
    event.target.value = ''
    if (!file) return

    const current = ++selection.current
    const problem = await validateImage(file)
    // U međuvremenu je izabran drugi fajl ili je izbor poništen.
    if (current !== selection.current) return

    setRejected(problem)
    if (!problem) onChange(file)
  }

  const handleRemove = () => {
    selection.current++
    setRejected(null)
    onChange(null)
  }

  const message = rejected || error
  const imageClass = 'size-full object-cover'

  return (
    <Field aria-labelledby={`${id}-label`}>
      <FieldTitle id={`${id}-label`} className="text-base font-bold">
        {label}
      </FieldTitle>
      {(!compact || value || currentUrl) && (
        <div className="grid aspect-4/3 max-w-90 place-items-center overflow-hidden rounded-lg bg-muted text-primary">
          {value ? (
            <img key="selected" ref={previewRef} alt="Pregled izabrane slike" className={imageClass} />
          ) : currentUrl ? (
            <img key="current" src={currentUrl} alt="Trenutna slika" className={imageClass} />
          ) : (
            <Image aria-hidden="true" className="size-10" />
          )}
        </div>
      )}
      <input
        ref={inputRef}
        type="file"
        accept={IMAGE_TYPES.join(',')}
        onChange={handleSelect}
        hidden
      />
      <div className="flex flex-wrap gap-2">
        <Button
          variant="outline"
          disabled={disabled}
          aria-describedby={`${id}-message`}
          onClick={() => inputRef.current.click()}
        >
          {value || currentUrl ? 'Promeni sliku' : 'Izaberi sliku'}
        </Button>
        {value && (
          <Button variant="ghost" disabled={disabled} onClick={handleRemove}>
            Poništi izbor
          </Button>
        )}
      </div>
      {message ? (
        <FieldError id={`${id}-message`}>{message}</FieldError>
      ) : (
        <FieldDescription id={`${id}-message`}>JPEG, PNG ili WebP, najviše 5 MB.</FieldDescription>
      )}
    </Field>
  )
}
