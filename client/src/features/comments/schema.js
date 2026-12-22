import { z } from 'zod'

// Pravila prate server (docs/api.md, POST /api/trails/<id>/comments).
export const commentSchema = z.object({
  title: z.string().trim().min(1, 'Unesite naslov.').max(120, 'Najviše 120 karaktera.'),
  body: z.string().trim().min(1, 'Unesite komentar.').max(2000, 'Najviše 2000 karaktera.'),
})

export const COMMENT_FIELDS = Object.keys(commentSchema.shape)
