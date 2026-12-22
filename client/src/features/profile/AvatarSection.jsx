import { useState } from 'react'
import { toast } from 'sonner'
import { removeAvatar, uploadAvatar } from '@/api/users'
import { ImagePicker } from '@/components/ImagePicker'
import { Modal } from '@/components/Modal'
import { UserAvatar } from '@/components/UserAvatar'
import { Button } from '@/components/ui/button'
import { useAuth } from '@/features/auth/useAuth'

/** Slika profila: izbor i čuvanje nove slike, i uklanjanje postojeće (uz potvrdu). */
export function AvatarSection({ user }) {
  const { refreshUser } = useAuth()
  const [file, setFile] = useState(null)
  const [busy, setBusy] = useState(null) // 'upload', 'remove' ili null
  const [error, setError] = useState(null)
  const [confirmOpen, setConfirmOpen] = useState(false)

  const upload = async () => {
    setBusy('upload')
    setError(null)
    try {
      await uploadAvatar(file)
      setFile(null)
      await refreshUser().catch(() => null)
      toast.success('Slika je sačuvana.')
    } catch (reason) {
      setError(reason.fields?.image ?? reason.message)
    } finally {
      setBusy(null)
    }
  }

  const remove = async () => {
    setBusy('remove')
    setError(null)
    try {
      await removeAvatar()
      setConfirmOpen(false)
      await refreshUser().catch(() => null)
      toast.success('Slika je uklonjena.')
    } catch (reason) {
      setConfirmOpen(false)
      setError(reason.message)
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="grid max-w-130 gap-6">
      <div className="flex items-center gap-4">
        <UserAvatar user={user} size="lg" />
        <div>
          <p className="font-bold">
            {user.first_name} {user.last_name}
          </p>
          <p className="text-muted-foreground">{user.email}</p>
        </div>
      </div>

      <ImagePicker
        label="Nova slika"
        value={file}
        onChange={setFile}
        error={error}
        disabled={busy !== null}
      />

      <div className="flex flex-wrap gap-3">
        <Button size="lg" disabled={!file} loading={busy === 'upload'} onClick={upload}>
          Sačuvaj sliku
        </Button>
        {user.image_url && (
          <Button
            variant="outline"
            size="lg"
            disabled={busy !== null}
            onClick={() => setConfirmOpen(true)}
          >
            Ukloni sliku
          </Button>
        )}
      </div>

      <Modal
        open={confirmOpen}
        onClose={() => busy === null && setConfirmOpen(false)}
        title="Ukloniti sliku profila?"
        description="Umesto slike biće prikazani vaši inicijali."
        footer={
          <>
            <Button variant="outline" disabled={busy === 'remove'} onClick={() => setConfirmOpen(false)}>
              Odustani
            </Button>
            <Button variant="destructive" loading={busy === 'remove'} onClick={remove}>
              Ukloni sliku
            </Button>
          </>
        }
      />
    </div>
  )
}