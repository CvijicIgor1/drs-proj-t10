import { createBrowserRouter } from 'react-router-dom'
import { Layout } from './components/Layout'
import { GuestRoute } from './features/auth/GuestRoute'
import { ProtectedRoute } from './features/auth/ProtectedRoute'
import { RoleRoute } from './features/auth/RoleRoute'
import { EditTrailPage } from './pages/EditTrailPage'
import { ErrorPage } from './pages/ErrorPage'
import { HomePage } from './pages/HomePage'
import { LoginPage } from './pages/LoginPage'
import { MyTrailsPage } from './pages/MyTrailsPage'
import { NewTrailPage } from './pages/NewTrailPage'
import { NotFoundPage } from './pages/NotFoundPage'
import { ProfilePage } from './pages/ProfilePage'
import { PlaceholderPage } from './pages/PlaceholderPage'
import { RegisterPage } from './pages/RegisterPage'
import { TrailPage } from './pages/TrailPage'
import { TrailsPage } from './pages/TrailsPage'

// Kad stranica bude gotova, PlaceholderPage se zameni njom.
// handle.title je naslov u kartici pregledača.

// Dostupno svima.
const publicPages = [
  { index: true, element: <HomePage /> },
  { path: '*', element: <NotFoundPage />, handle: { title: 'Stranica ne postoji' } },
]

// Samo neprijavljenima: prijavljen korisnik ide na početnu ili tražnu stranicu.
const guestPages = [
  {
    element: <GuestRoute />,
    children: [
      { path: 'prijava', element: <LoginPage />, handle: { title: 'Prijava' } },
      { path: 'registracija', element: <RegisterPage />, handle: { title: 'Registracija' } },
    ],
  },
]

// Svaki prijavljeni korisnik.
const userPages = [
  { path: 'profil', element: <ProfilePage />, handle: { title: 'Moj profil' } },
  { path: 'staze', element: <TrailsPage />, handle: { title: 'Staze' } },
  { path: 'staze/:id', element: <TrailPage />, handle: { title: 'Staza' } },
  { path: 'dnevnik', element: <PlaceholderPage />, handle: { title: 'Dnevnik prelazaka' } },
  { path: 'obavestenja', element: <PlaceholderPage />, handle: { title: 'Obaveštenja' } },
  { path: 'autori/:id', element: <PlaceholderPage />, handle: { title: 'Autor' } },
]

// Samo autori.
const authorPages = [
  { path: 'staze/nova', element: <NewTrailPage />, handle: { title: 'Nova staza' } },
  { path: 'staze/:id/izmena', element: <EditTrailPage />, handle: { title: 'Izmena staze' } },
]

// Planinari i autori: omiljene i praćene staze. Administrator ih nema.
const hikerPages = [
  { path: 'moje-staze', element: <MyTrailsPage />, handle: { title: 'Moje staze' } },
]

// Samo administratori.
const adminPages = [
  {
    path: 'admin',
    lazy: async () => ({ Component: (await import('./pages/AdminPage')).AdminPage }),
    handle: { title: 'Administracija' },
  },
]

const pages = [
  ...publicPages,
  ...guestPages,
  {
    element: <ProtectedRoute />,
    children: [
      ...userPages,
      { element: <RoleRoute roles={['planinar', 'autor']} />, children: hikerPages },
      { element: <RoleRoute roles={['autor']} />, children: authorPages },
      { element: <RoleRoute roles={['administrator']} />, children: adminPages },
    ],
  },
]

if (import.meta.env.DEV) {
  pages.push({
    path: 'razvoj/komponente',
    handle: { title: 'Komponente' },
    lazy: async () => ({ Component: (await import('./pages/ComponentsPage')).ComponentsPage }),
  })
}

export const router = createBrowserRouter([
  {
    element: <Layout />,
    errorElement: <ErrorPage />,
    hydrateFallbackElement: <></>,
    // Greška na stranici ostavlja zaglavlje i navigaciju na mestu.
    children: [{ errorElement: <ErrorPage />, children: pages }],
  },
])
