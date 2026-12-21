import { cn } from 'cn'
import { Outlet, ScrollRestoration, useMatch, useMatches } from 'react-router-dom'
import { useEngineHealth } from '@/hooks/useEngineHealth'
import { usePageTitle } from '@/hooks/usePageTitle'
import { ErrorMessage } from './ErrorMessage'
import { Footer } from './Footer'
import { Header } from './Header'

export function Layout() {
  const { error, checking, retry } = useEngineHealth()
  const isHome = Boolean(useMatch('/'))
  const isLogin = Boolean(useMatch('/prijava'))
  const isRegister = Boolean(useMatch('/registracija'))
  // Početna, prijava i registracija zauzimaju ceo ekran, sa zaglavljem preko fotografije.
  const fullBleed = isHome || isLogin || isRegister
  const matches = useMatches()
  usePageTitle(matches.at(-1)?.handle?.title)

  return (
    <div className="flex min-h-dvh flex-col">
      <a
        href="#sadrzaj"
        className="absolute -top-16 left-4 z-30 rounded-lg bg-background px-4 py-2 text-primary focus:top-3"
      >
        Pređi na sadržaj
      </a>
      {error && (
        <div className="px-4 py-3">
          <ErrorMessage
            error={error}
            title="Aplikacija trenutno ne radi kako treba"
            onRetry={retry}
            retrying={checking}
          />
        </div>
      )}
      <div className="relative flex flex-1 flex-col">
        <Header overlay={fullBleed} />
        <main
          id="sadrzaj"
          tabIndex={-1}
          className={cn('flex-1 outline-none', !fullBleed && 'page-width pt-6 pb-18')}
        >
          <Outlet />
        </main>
      </div>
      <Footer />
      <ScrollRestoration />
    </div>
  )
}
