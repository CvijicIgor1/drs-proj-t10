import { useCallback, useEffect, useRef, useState } from 'react'
import { getHealth } from '../api/health'

/** Proverava da li Engine radi. `error` je null dok je sve u redu. */
export function useEngineHealth() {
  const [error, setError] = useState(null)
  const [checking, setChecking] = useState(false)
  const controller = useRef(null)

  const load = useCallback(() => {
    controller.current?.abort()
    const current = new AbortController()
    controller.current = current

    return getHealth({ signal: current.signal })
      .then(
        () => null,
        (reason) => reason,
      )
      .then((reason) => {
        if (current.signal.aborted) return
        setError(reason)
        setChecking(false)
      })
  }, [])

  useEffect(() => {
    load()
    return () => controller.current?.abort()
  }, [load])

  const retry = () => {
    setChecking(true)
    return load()
  }

  return { error, checking, retry }
}
