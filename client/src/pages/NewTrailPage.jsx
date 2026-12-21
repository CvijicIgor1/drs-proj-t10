import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { createTrail } from '@/api/trails'
import { TrailForm } from '@/features/trails/TrailForm'
import { EMPTY_TRAIL } from '@/features/trails/trailFormSchema'

export function NewTrailPage() {
  const navigate = useNavigate()

  const handleSaved = (trail) => {
    toast.success('Staza je objavljena.')
    navigate(`/staze/${trail.id}`, { replace: true })
  }

  return (
    <div className="grid gap-8">
      <div>
        <h1>Nova staza</h1>
        <p className="mt-2 text-muted-foreground">Sva polja su obavezna, osim opreme i oznaka.</p>
      </div>
      <TrailForm
        defaultValues={EMPTY_TRAIL}
        onSave={createTrail}
        onSaved={handleSaved}
        cancelTo="/staze"
        submitLabel="Objavi stazu"
      />
    </div>
  )
}
