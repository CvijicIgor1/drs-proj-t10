import { cn } from 'cn'
import { Mountain } from 'lucide-react'
import { useState } from 'react'

/** Fotografija staze. Ako ne može da se učita, ostaje podloga sa ikonicom. */
export function TrailPhoto({ src, alt = '', className, ...rest }) {
  const [failedSrc, setFailedSrc] = useState(null)

  if (!src || failedSrc === src) {
    return (
      <div className={cn('grid place-items-center bg-muted text-muted-foreground', className)}>
        <Mountain aria-hidden="true" className="size-12" />
      </div>
    )
  }
  return (
    <img
      src={src}
      alt={alt}
      className={cn('bg-muted object-cover', className)}
      onError={() => setFailedSrc(src)}
      {...rest}
    />
  )
}
