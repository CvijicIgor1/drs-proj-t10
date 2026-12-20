import { useEffect, useState } from 'react'

const DURATION_MS = 1000

/** Odbrojava od 0 do `value`. Ko je isključio animacije, odmah dobija `value`. */
export function useCountUp(value) {
  const [animated] = useState(
    () => !window.matchMedia('(prefers-reduced-motion: reduce)').matches,
  )
  const [progress, setProgress] = useState(animated ? 0 : 1)

  useEffect(() => {
    if (!animated) return
    let frame
    let start
    const step = (now) => {
      start ??= now
      const elapsed = Math.min((now - start) / DURATION_MS, 1)
      setProgress(1 - (1 - elapsed) ** 3)
      if (elapsed < 1) frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
    return () => cancelAnimationFrame(frame)
  }, [animated])

  return value * progress
}
