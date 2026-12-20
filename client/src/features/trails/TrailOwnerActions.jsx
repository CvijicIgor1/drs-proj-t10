import { Pencil, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { deleteTrail } from '@/api/trails'
import { ErrorMessage } from '@/components/ErrorMessage'
import { Modal } from '@/components/Modal'
import { Button } from '@/components/ui/button'

/** Izmena i brisanje. Prikazuje se samo vlasniku, a pravo ionako proverava server. */
export function TrailOwnerActions({ trail }) {
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState(null)

  const close = () => {
    if (deleting) return
    setOpen(false)
    setError(null)
  }

  const handleDelete = async () => {
    setDeleting(true)
    setError(null)
    try {
      await deleteTrail(trail.id)
    } catch (reason) {
      setError(reason)
      setDeleting(false)
      return
    }
    toast.success('Staza je obrisana.')
    navigate('/staze', { replace: true })
  }

  return (
    <div className="flex flex-wrap gap-3">
      <Button asChild variant="outline">
        <Link to={`/staze/${trail.id}/izmena`} viewTransition>
          <Pencil aria-hidden="true" />
          Izmeni
        </Link>
      </Button>
      <Button variant="destructive" onClick={() => setOpen(true)}>
        <Trash2 aria-hidden="true" />
        Obriši
      </Button>

      <Modal
        open={open}
        onClose={close}
        title="Obrisati stazu?"
        description={`„${trail.name}“ će biti trajno obrisana, zajedno sa ocenama i komentarima.`}
        footer={
          <>
            <Button variant="outline" onClick={close} disabled={deleting}>
              Odustani
            </Button>
            <Button variant="destructive" onClick={handleDelete} loading={deleting}>
              Obriši stazu
            </Button>
          </>
        }
      >
        {error && <ErrorMessage error={error} title="Staza nije obrisana" />}
      </Modal>
    </div>
  )
}
