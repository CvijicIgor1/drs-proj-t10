import { useState } from 'react'
import { RequestsPanel } from '@/features/admin/RequestsPanel'
import { UsersPanel } from '@/features/admin/UsersPanel'

export function AdminPage() {
  const [tab, setTab] = useState('requests')
  return (
    <div className="grid gap-8">
      <h1>Administracija</h1>
      <div role="tablist" aria-label="Administracija" className="flex flex-wrap gap-2 border-b border-border">
        <button type="button" role="tab" aria-selected={tab === 'requests'} onClick={() => setTab('requests')} className="min-h-11 border-b-3 px-4 font-bold aria-selected:border-primary aria-selected:text-primary">Zahtevi</button>
        <button type="button" role="tab" aria-selected={tab === 'users'} onClick={() => setTab('users')} className="min-h-11 border-b-3 px-4 font-bold aria-selected:border-primary aria-selected:text-primary">Korisnici</button>
      </div>
      {tab === 'requests' ? <RequestsPanel /> : <UsersPanel />}
    </div>
  )
}
