import { useCallback, useEffect, useState } from 'react'

/**
 * Učitava podatke i prekida zahtev kad se stranica zatvori ili se zahtev promeni.
 * `request` prima { signal } i mora biti stabilan (funkcija van komponente ili
 * useCallback), jer njegova promena pokreće novo učitavanje. Dok traje,
 * `data` zadržava prethodni rezultat.
 */
export function useApi(request) {
  const [attempt, setAttempt] = useState(0)
  const [result, setResult] = useState({ data: null, error: null })

  useEffect(() => {
    const controller = new AbortController()
    request({ signal: controller.signal })
      .then(
        (data) => ({ data, error: null }),
        (error) => ({ data: null, error }),
      )
      .then((next) => {
        if (!controller.signal.aborted) setResult({ ...next, request, attempt })
      })
    return () => controller.abort()
  }, [request, attempt])

  const loading = result.request !== request || result.attempt !== attempt
  const reload = useCallback(() => setAttempt((value) => value + 1), [])

  return { data: result.data, error: loading ? null : result.error, loading, reload }
}
