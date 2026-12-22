import { useCallback, useEffect, useRef, useState } from 'react'
import { toast } from 'sonner'

/**
 * Stanje koje se menja odmah, pre odgovora servera. `update(next, request)`
 * prikaže `next`, pa pozove `request()`, koji vraća stanje sa servera. Ako
 * zahtev ne uspe, vraća se poslednje potvrđeno stanje i prikazuje poruka.
 * Kod više brzih izmena prikazuje se odgovor samo poslednje.
 */
export function useOptimisticState(initial, failureMessage) {
  const [value, setValue] = useState(initial)
  const confirmed = useRef(initial)
  const latest = useRef(0)
  const mounted = useRef(true)

  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
    }
  }, [])

  const update = useCallback(
    async (next, request) => {
      const id = ++latest.current
      setValue(next)
      try {
        const result = await request()
        confirmed.current = result
        if (mounted.current && id === latest.current) setValue(result)
        return true
      } catch (error) {
        if (mounted.current && id === latest.current) {
          setValue(confirmed.current)
          toast.error(failureMessage, { description: error.message })
        }
        return false
      }
    },
    [failureMessage],
  )

  return [value, update]
}
