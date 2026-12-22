import { cn } from 'cn'
import { Bell, LogOut, Menu, X } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { UserAvatar } from '@/components/UserAvatar'
import { getAdminRoleRequests } from '@/api/users'
import { useAuth } from '@/features/auth/useAuth'
import { useApi } from '@/hooks/useApi'
import { useSocketEvent } from '@/hooks/useSocketEvent'
import { Logo } from './Logo'

const STAZE = { to: '/staze', label: 'Staze', end: true }
const DNEVNIK = { to: '/dnevnik', label: 'Dnevnik' }
const MOJE_STAZE = { to: '/moje-staze', label: 'Moje staze' }

// Navigacija zavisi od uloge. Neprijavljen korisnik nema glavnih veza.
const LINKS_BY_ROLE = {
  planinar: [STAZE, MOJE_STAZE, DNEVNIK],
  autor: [
    STAZE,
    MOJE_STAZE,
    DNEVNIK,
    { to: '/staze/nova', label: 'Dodaj stazu' },
  ],
  administrator: [STAZE, { to: '/admin', label: 'Administracija' }],
}

const linkClass = ({ isActive }) =>
  cn(
    'flex min-h-11 items-center border-b-3 border-transparent font-semibold transition-colors hover:border-accent/60',
    isActive && 'border-accent font-extrabold',
  )

const mobileLinkClass = ({ isActive }) =>
  cn('flex min-h-12 items-center font-semibold', isActive && 'font-extrabold text-primary')

/** `overlay` postavlja zaglavlje preko fotografije na početnoj. */
export function Header({ overlay = false }) {
  const { key } = useLocation()
  const navigate = useNavigate()
  const { user, status, logout } = useAuth()
  const countRequest = useCallback((options) =>
    user?.role === 'administrator'
      ? getAdminRoleRequests({ status: 'na_cekanju', page: 1, per_page: 1 }, options)
      : Promise.resolve(null), [user?.role])
  const pendingRequests = useApi(countRequest)
  const reloadPendingRequests = pendingRequests.reload
  useSocketEvent('role_request:new', reloadPendingRequests)
  useEffect(() => {
    const update = () => reloadPendingRequests()
    window.addEventListener('role-request-updated', update)
    return () => window.removeEventListener('role-request-updated', update)
  }, [reloadPendingRequests])
  // Meni pamti na kojoj je adresi otvoren, pa se sam zatvara posle navigacije.
  const [openedAt, setOpenedAt] = useState(null)
  const menuOpen = openedAt === key

  const links = user ? (LINKS_BY_ROLE[user.role] ?? []).map((link) =>
    link.to === '/admin' && pendingRequests.data?.total
      ? { ...link, label: `${link.label} (${pendingRequests.data.total})` }
      : link,
  ) : []
  const isGuest = status !== 'loading' && !user

  const mobileLinks = user
    ? [...links, { to: '/profil', label: 'Moj profil' }]
    : isGuest
      ? [
          { to: '/prijava', label: 'Prijava' },
          { to: '/registracija', label: 'Registracija' },
        ]
      : []

  const handleLogout = async () => {
    setOpenedAt(null)
    // Prvo se ide na početnu, da zaštićena stranica ne preusmeri na prijavu.
    navigate('/', { replace: true })
    await logout()
    toast.success('Odjavljeni ste.')
  }

  return (
    <header
      className={cn('relative z-10', overlay && 'absolute inset-x-0 top-0 text-white')}
      onKeyDown={(event) => event.key === 'Escape' && setOpenedAt(null)}
    >
      <div className="page-width flex min-h-18 items-center justify-between gap-4">
        <Link
          to="/"
          viewTransition
          className="flex min-h-11 items-center gap-2.5 text-lg leading-tight font-extrabold"
        >
          <span className={cn(!overlay && 'text-primary')}>
            <Logo />
          </span>
          Planinarske staze
        </Link>

        <nav aria-label="Glavna navigacija" className="hidden gap-7 lg:flex">
          {links.map(({ label, ...link }) => (
            <NavLink key={link.to} {...link} viewTransition className={linkClass}>
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="flex shrink-0 items-center gap-2">
          {user && (
            <>
              <Button
                asChild
                variant={overlay ? 'glass' : 'ghost'}
                size="icon"
                className={cn('group', !overlay && 'bg-muted text-foreground')}
              >
                <NavLink to="/obavestenja" viewTransition aria-label="Obaveštenja">
                  <Bell aria-hidden="true" className="group-hover:animate-ring" />
                </NavLink>
              </Button>
              <Button
                asChild
                variant={overlay ? 'glass' : 'outline'}
                className="hidden lg:inline-flex"
              >
                <Link to="/profil" viewTransition>
                  <UserAvatar user={user} size="sm" />
                  <span className="max-w-32 truncate">{user.first_name}</span>
                </Link>
              </Button>
              <Button
                variant={overlay ? 'light' : 'default'}
                className="hidden lg:inline-flex"
                onClick={handleLogout}
              >
                <LogOut aria-hidden="true" />
                Odjavi se
              </Button>
            </>
          )}
          {isGuest && (
            <>
              <Button
                asChild
                variant={overlay ? 'glass' : 'outline'}
                className="hidden lg:inline-flex"
              >
                <Link to="/registracija" viewTransition>
                  Registracija
                </Link>
              </Button>
              <Button
                asChild
                variant={overlay ? 'light' : 'default'}
                className="hidden lg:inline-flex"
              >
                <Link to="/prijava" viewTransition>
                  Prijavi se
                </Link>
              </Button>
            </>
          )}
          <Button
            variant={overlay ? 'light' : 'default'}
            size="icon"
            className="lg:hidden"
            aria-label="Meni"
            aria-expanded={menuOpen}
            aria-controls="mobilni-meni"
            onClick={() => setOpenedAt(menuOpen ? null : key)}
          >
            {menuOpen ? <X aria-hidden="true" /> : <Menu aria-hidden="true" />}
          </Button>
        </div>
      </div>

      {menuOpen && (
        <nav
          id="mobilni-meni"
          aria-label="Glavna navigacija"
          className="absolute inset-x-3 top-17 grid animate-in rounded-2xl bg-background px-6 py-2.5 text-foreground shadow-float duration-200 fade-in slide-in-from-top-3 lg:hidden"
        >
          {mobileLinks.map(({ label, ...link }) => (
            <NavLink key={link.to} {...link} viewTransition className={mobileLinkClass}>
              {label}
            </NavLink>
          ))}
          {user && (
            <button
              type="button"
              onClick={handleLogout}
              className="flex min-h-12 items-center gap-2 text-left font-semibold"
            >
              <LogOut aria-hidden="true" className="size-5" />
              Odjavi se
            </button>
          )}
        </nav>
      )}
    </header>
  )
}
