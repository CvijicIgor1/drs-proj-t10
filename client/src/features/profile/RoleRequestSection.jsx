import { useCallback, useState } from 'react'
import { toast } from 'sonner'
import { getMyRoleRequests, submitRoleRequest } from '@/api/users'
import { Button } from '@/components/ui/button'
import { useApi } from '@/hooks/useApi'
import { useSocketEvent } from '@/hooks/useSocketEvent'
import { useAuth } from '@/features/auth/useAuth'

const STATUS = {
  na_cekanju: 'Zahtev je na čekanju.',
  odobren: 'Zahtev je odobren. Sada možete da dodajete staze.',
  odbijen: 'Zahtev je odbijen.',
}

export function RoleRequestSection({ user }) {
  const { refreshUser } = useAuth()
  const { data, error, loading, reload } = useApi(getMyRoleRequests)
  const [sending, setSending] = useState(false)
  const latest = data?.[0]

  const decided = useCallback((event) => {
    if (latest && event.id !== latest.id) return
    reload()
    refreshUser().catch(() => null)
  }, [latest, refreshUser, reload])
  useSocketEvent('role_request:decided', decided)

  if (user.role !== 'planinar' && latest?.status !== 'odobren') return null

  const handleSubmit = async () => {
    setSending(true)
    try {
      await submitRoleRequest()
      toast.success('Zahtev za ulogu autora je poslat.')
      reload()
    } catch (submitError) {
      toast.error(submitError.message)
    } finally {
      setSending(false)
    }
  }

  return (
    <section className="grid max-w-130 gap-4">
      <h2>Zahtev za ulogu autora</h2>
      {loading ? <p className="text-muted-foreground">Učitavanje zahteva…</p> : null}
      {error ? <p role="alert" className="text-destructive">{error.message}</p> : null}
      {!loading && latest && (
        <div className="rounded-2xl border border-border bg-muted p-5">
          <p className="font-bold">{STATUS[latest.status]}</p>
          {latest.status === 'odbijen' && latest.rejection_reason && (
            <p className="mt-2">Razlog: {latest.rejection_reason}</p>
          )}
        </div>
      )}
      {!loading && data && (!latest || latest.status === 'odbijen') && (
        <Button className="w-fit" loading={sending} onClick={handleSubmit}>
          Postani autor
        </Button>
      )}
    </section>
  )
}
