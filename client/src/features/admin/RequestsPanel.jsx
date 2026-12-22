import { useCallback, useState } from 'react'
import { toast } from 'sonner'
import { approveRoleRequest, getAdminRoleRequests, rejectRoleRequest } from '@/api/users'
import { EmptyState } from '@/components/EmptyState'
import { ErrorMessage } from '@/components/ErrorMessage'
import { Loading } from '@/components/Loading'
import { Modal } from '@/components/Modal'
import { Pagination } from '@/components/Pagination'
import { TextField } from '@/components/FormField'
import { Button } from '@/components/ui/button'
import { useApi } from '@/hooks/useApi'
import { useSocketEvent } from '@/hooks/useSocketEvent'

const PER_PAGE = 10
const STATUS = { na_cekanju: 'Na čekanju', odobren: 'Odobren', odbijen: 'Odbijen' }

export function RequestsPanel() {
  const [status, setStatus] = useState('na_cekanju')
  const [page, setPage] = useState(1)
  const [rejecting, setRejecting] = useState(null)
  const [reason, setReason] = useState('')
  const [busyRequestId, setBusyRequestId] = useState(null)
  const request = useCallback((options) => getAdminRoleRequests({ status, page, per_page: PER_PAGE }, options), [status, page])
  const { data, error, loading, reload } = useApi(request)

  useSocketEvent('role_request:new', (event) => {
    setPage(1)
    reload()
    if (event) toast.info('Stigao je novi zahtev za ulogu autora.')
  })

  const decide = async (item, approve) => {
    setBusyRequestId(item.id)
    try {
      if (approve) await approveRoleRequest(item.id)
      else await rejectRoleRequest(item.id, reason.trim())
      window.dispatchEvent(new Event('role-request-updated'))
      toast.success(approve ? 'Zahtev je odobren.' : 'Zahtev je odbijen.')
      setRejecting(null)
      setReason('')
      reload()
    } catch (actionError) {
      toast.error(actionError.message)
    } finally {
      setBusyRequestId(null)
    }
  }

  return (
    <section className="grid gap-5">
      <div className="flex flex-wrap gap-2" role="group" aria-label="Filter statusa zahteva">
        {[['na_cekanju', 'Na čekanju'], ['', 'Svi'], ['odobren', 'Odobreni'], ['odbijen', 'Odbijeni']].map(([value, label]) => (
          <button key={label} type="button" aria-pressed={status === value} onClick={() => { setStatus(value); setPage(1) }} className="min-h-11 rounded-full border border-border px-4 font-semibold aria-pressed:border-primary aria-pressed:bg-primary aria-pressed:text-primary-foreground">{label}</button>
        ))}
      </div>
      {loading && <Loading />}
      {error && <ErrorMessage error={error} onRetry={reload} />}
      {!loading && data?.items.length === 0 && <EmptyState title="Nema zahteva" description="Zahtevi će se pojaviti ovde kada ih planinari pošalju." />}
      {!loading && data?.items.length > 0 && (
        <div className="grid gap-5">
          <div className="overflow-x-auto rounded-2xl border border-border">
            <table className="w-full min-w-150 text-left text-sm">
              <thead className="bg-muted"><tr><th className="p-3">Korisnik</th><th className="p-3">Poslato</th><th className="p-3">Status</th><th className="p-3">Radnje</th></tr></thead>
              <tbody>{data.items.map((item) => <tr key={item.id} className="border-t border-border align-top">
                <td className="p-3"><strong>{item.user.first_name} {item.user.last_name}</strong><br /><span className="text-muted-foreground">{item.user.email}</span>{item.rejection_reason && <p className="mt-1 max-w-80">Razlog: {item.rejection_reason}</p>}</td>
                <td className="p-3">{new Date(item.created_at).toLocaleDateString('sr-Latn')}</td>
                <td className="p-3">{STATUS[item.status]}</td>
                <td className="p-3">{item.status === 'na_cekanju' && <div className="flex flex-wrap gap-2"><Button size="sm" onClick={() => decide(item, true)} loading={busyRequestId === item.id} disabled={busyRequestId !== null}>Odobri</Button><Button size="sm" variant="outline" disabled={busyRequestId !== null} onClick={() => { setRejecting(item); setReason('') }}>Odbij</Button></div>}</td>
              </tr>)}</tbody>
            </table>
          </div>
          <Pagination page={data.page} perPage={data.per_page} total={data.total} onPageChange={setPage} />
        </div>
      )}
      <Modal open={Boolean(rejecting)} onClose={() => busyRequestId === null && setRejecting(null)} title="Odbijanje zahteva" description="Unesite razlog koji će korisnik videti na svom profilu.">
        <div className="grid gap-4"><TextField label="Razlog odbijanja" multiline rows={4} maxLength={1000} required value={reason} onChange={(event) => setReason(event.target.value)} /><div className="flex justify-end gap-2"><Button variant="outline" disabled={busyRequestId !== null} onClick={() => setRejecting(null)}>Otkaži</Button><Button variant="destructive" disabled={!reason.trim()} loading={busyRequestId === rejecting?.id} onClick={() => decide(rejecting, false)}>Odbij zahtev</Button></div></div>
      </Modal>
    </section>
  )
}
