import { useRouteError } from 'react-router-dom'
import { ApiError } from '@/api/errors'
import { ErrorMessage } from '@/components/ErrorMessage'

const UNEXPECTED = { message: 'Došlo je do neočekivane greške. Pokušajte ponovo.' }

/** Prikazuje se umesto prazne stranice kada neka komponenta baci grešku. */
export function ErrorPage() {
  const error = useRouteError()

  return (
    <div className="mx-auto max-w-180 px-4 py-8">
      <h1 className="mb-6">Stranica ne može da se prikaže</h1>
      <ErrorMessage
        error={error instanceof ApiError ? error : UNEXPECTED}
        onRetry={() => window.location.reload()}
      />
      {/* Običan link ponovo učitava aplikaciju i tako čisti grešku. */}
      <a href="/" className="mt-6 inline-block text-primary underline">
        Nazad na početnu
      </a>
    </div>
  )
}
