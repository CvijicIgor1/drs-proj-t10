import { useEffect, useRef } from 'react'

/**
 * Pomera slojeve scene na skrol i miš. Sloj se obeležava sa `data-depth`
 * (pomeraj na skrol), `data-mouse` (pikseli levo-desno) i `data-zoom`.
 */
export function useParallax() {
  const ref = useRef(null)

  useEffect(() => {
    const scene = ref.current
    const layers = [...scene.querySelectorAll('[data-depth]')]
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)')
    let frame = 0
    let mouse = 0

    const update = () => {
      frame = 0
      const { top, height } = scene.getBoundingClientRect()
      const scrolled = reduced.matches ? 0 : Math.min(height, Math.max(0, -top))
      const shift = reduced.matches ? 0 : mouse

      for (const layer of layers) {
        const { depth, mouse: reach, zoom } = layer.dataset
        const scale = 1 + (zoom * scrolled) / height
        layer.style.transform = `translate(${shift * reach}px, ${scrolled * depth}px) scale(${scale})`
      }
    }
    const schedule = () => {
      frame ||= requestAnimationFrame(update)
    }
    const handleMouse = (event) => {
      mouse = event.clientX / window.innerWidth - 0.5
      schedule()
    }

    window.addEventListener('scroll', schedule, { passive: true })
    window.addEventListener('mousemove', handleMouse)
    reduced.addEventListener('change', schedule)
    return () => {
      cancelAnimationFrame(frame)
      window.removeEventListener('scroll', schedule)
      window.removeEventListener('mousemove', handleMouse)
      reduced.removeEventListener('change', schedule)
    }
  }, [])

  return ref
}
