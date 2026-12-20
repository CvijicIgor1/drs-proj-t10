import { createBrowserRouter } from 'react-router-dom'
import { Layout } from './components/Layout'
import { ErrorPage } from './pages/ErrorPage'
import { HomePage } from './pages/HomePage'
import { NotFoundPage } from './pages/NotFoundPage'
import { PlaceholderPage } from './pages/PlaceholderPage'
import { TrailPage } from './pages/TrailPage'
import { TrailsPage } from './pages/TrailsPage'

// Kad stranica bude gotova, PlaceholderPage se zameni njom.
// handle.title je naslov u kartici pregledača.
const pages = [
  { index: true, element: <HomePage /> },
  { path: 'prijava', element: <PlaceholderPage />, handle: { title: 'Prijava' } },
  { path: 'registracija', element: <PlaceholderPage />, handle: { title: 'Registracija' } },
  { path: 'profil', element: <PlaceholderPage />, handle: { title: 'Moj profil' } },
  { path: 'staze', element: <TrailsPage />, handle: { title: 'Staze' } },
  { path: 'staze/nova', element: <PlaceholderPage />, handle: { title: 'Nova staza' } },
  { path: 'staze/:id', element: <TrailPage />, handle: { title: 'Staza' } },
  { path: 'staze/:id/izmena', element: <PlaceholderPage />, handle: { title: 'Izmena staze' } },
  { path: 'moje-staze', element: <PlaceholderPage />, handle: { title: 'Moje staze' } },
  { path: 'dnevnik', element: <PlaceholderPage />, handle: { title: 'Dnevnik prelazaka' } },
  { path: 'obavestenja', element: <PlaceholderPage />, handle: { title: 'Obaveštenja' } },
  { path: 'autori/:id', element: <PlaceholderPage />, handle: { title: 'Autor' } },
  { path: 'admin', element: <PlaceholderPage />, handle: { title: 'Administracija' } },
  { path: '*', element: <NotFoundPage />, handle: { title: 'Stranica ne postoji' } },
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
