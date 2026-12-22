import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { createComment } from '@/api/comments'
import { ErrorMessage } from '@/components/ErrorMessage'
import { TextField } from '@/components/FormField'
import { ImagePicker } from '@/components/ImagePicker'
import { Button } from '@/components/ui/button'
import { applyServerErrors } from '@/features/auth/forms'
import { COMMENT_FIELDS, commentSchema } from './schema'

/** Novi komentar sa naslovom, tekstom i opcionom slikom. `onCreated` dobija komentar sa servera. */
export function CommentForm({ trailId, onCreated }) {
  const [image, setImage] = useState(null)
  const [imageError, setImageError] = useState(null)
  const [failure, setFailure] = useState(null)
  const {
    register,
    handleSubmit,
    reset,
    setError,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(commentSchema),
    defaultValues: { title: '', body: '' },
  })

  const onSubmit = handleSubmit(async (values) => {
    setFailure(null)
    setImageError(null)
    let comment
    try {
      comment = await createComment(trailId, values, image)
    } catch (error) {
      const imageMessage = typeof error.fields?.image === 'string' ? error.fields.image : null
      if (imageMessage) setImageError(imageMessage)
      const shown = applyServerErrors(error, setError, COMMENT_FIELDS)
      if (!shown && !imageMessage) setFailure(error)
      return
    }
    reset()
    setImage(null)
    onCreated(comment)
    toast.success('Komentar je objavljen.')
  })

  return (
    <form noValidate onSubmit={onSubmit} className="grid gap-4" aria-label="Novi komentar">
      {failure && <ErrorMessage error={failure} title="Komentar nije objavljen" />}
      <TextField
        label="Naslov"
        maxLength={120}
        error={errors.title?.message}
        {...register('title')}
      />
      <TextField
        label="Komentar"
        multiline
        rows={4}
        maxLength={2000}
        error={errors.body?.message}
        {...register('body')}
      />
      <ImagePicker
        label="Slika (opciono)"
        compact
        value={image}
        onChange={(file) => {
          setImage(file)
          setImageError(null)
        }}
        error={imageError}
        disabled={isSubmitting}
      />
      <div>
        <Button type="submit" loading={isSubmitting}>
          Objavi komentar
        </Button>
      </div>
    </form>
  )
}
