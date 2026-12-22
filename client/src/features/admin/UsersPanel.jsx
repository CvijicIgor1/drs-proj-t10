import { useCallback, useEffect, useState } from 'react'
import { toast } from 'sonner'
import { deleteAdminUser, getAdminUsers } from '@/api/users'
import { EmptyState } from '@/components/EmptyState'
import { ErrorMessage } from '@/components/ErrorMessage'
import { Loading } from '@/components/Loading'
import { Modal } from '@/components/Modal'
import { Pagination } from '@/components/Pagination'
import { TextField, SelectField } from '@/components/FormField'
import { Button } from '@/components/ui/button'
import { useApi } from '@/hooks/useApi'
import { useCurrentUser } from '@/hooks/useCurrentUser'

const PER_PAGE = 20
const ROLE_OPTIONS = [
  { value: 'planinar', label: 'Planinar' },
  { value: 'autor', label: 'Autor' },
  { value: 'administrator', label: 'Administrator' },
]
const ROLE_LABELS = { planinar: 'Planinar', autor: 'Autor', administrator: 'Administrator' }

export function UsersPanel() {
  const currentUser = useCurrentUser()
  const [search, setSearch] = useState('')
  const [query, setQuery] = useState('')
  const [role, setRole] = useState('')
  const [page, setPage] = useState(1)
  const [deleting, setDeleting] = useState(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const timer = setTimeout(() => setQuery(search.trim()), 300)
    return () => clearTimeout(timer)
  }, [search])

  const request = useCallback((options) => getAdminUsers({ q: query || undefined, role: role || undefined, page, per_page: PER_PAGE }, options), [query, role, page])
  const { data, error, loading, reload } = useApi(request)

  const removeUser = async () => {
    if (!deleting) return
    setBusy(true)
    try {
      await deleteAdminUser(deleting.id)
      toast.success('Korisnički nalog je obrisan.')
      setDeleting(null)
      reload()
    } catch (deleteError) {
      toast.error(deleteError.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="grid gap-5">
      <div className="grid gap-4 sm:grid-cols-2">
        <TextField label="Pretraga korisnika" type="search" placeholder="Ime, prezime ili imejl" value={search} onChange={(event) => { setSearch(event.target.value); setPage(1) }} />
        <SelectField label="Uloga" value={role} onChange={(event) => { setRole(event.target.value); setPage(1) }} placeholder="Sve uloge" options={ROLE_OPTIONS} />
      </div>
      {loading && <Loading />}
      {error && <ErrorMessage error={error} onRetry={reload} />}
      {!loading && data?.items.length === 0 && <EmptyState title="Nema korisnika" description="Promenite pretragu ili filter uloge." />}
      {!loading && data?.items.length > 0 && (
        <div className="grid gap-5">
          <div className="overflow-x-auto rounded-2xl border border-border">
            <table className="w-full min-w-180 text-left text-sm">
              <thead className="bg-muted"><tr><th className="p-3">Korisnik</th><th className="p-3">Imejl</th><th className="p-3">Uloga</th><th className="p-3">Pridružio/la se</th><th className="p-3">Radnje</th></tr></thead>
              <tbody>{data.items.map((user) => <tr key={user.id} className="border-t border-border">
                <td className="p-3 font-semibold">{user.first_name} {user.last_name}</td><td className="p-3">{user.email}</td><td className="p-3">{ROLE_LABELS[user.role]}</td><td className="p-3">{new Date(user.created_at).toLocaleDateString('sr-Latn')}</td>
                <td className="p-3">{user.id !== currentUser.id && <Button variant="destructive" size="sm" onClick={() => setDeleting(user)}>Obriši nalog</Button>}</td>
              </tr>)}</tbody>
            </table>
          </div>
          <Pagination page={data.page} perPage={data.per_page} total={data.total} onPageChange={setPage} />
        </div>
      )}
      <Modal open={Boolean(deleting)} onClose={() => !busy && setDeleting(null)} title="Obriši korisnički nalog" description={deleting ? `Da li ste sigurni da želite da obrišete nalog korisnika ${deleting.first_name} ${deleting.last_name}? Biće obrisane i njegove/njene staze.` : undefined}>
        <div className="flex justify-end gap-2"><Button variant="outline" onClick={() => setDeleting(null)}>Otkaži</Button><Button variant="destructive" loading={busy} onClick={removeUser}>Obriši nalog</Button></div>
      </Modal>
    </section>
  )
}
