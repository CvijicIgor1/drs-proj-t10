import { ChevronLeft, ChevronRight } from 'lucide-react'
import { Button } from '@/components/ui/button'

// Prva, poslednja i stranice oko trenutne; null je preskočeni deo.
function visiblePages(page, last) {
  const pages = [...new Set([1, page - 1, page, page + 1, last])].filter(
    (value) => value >= 1 && value <= last,
  )
  return pages.flatMap((value, index) =>
    index > 0 && value - pages[index - 1] > 1 ? [null, value] : [value],
  )
}

/** Prima `page`, `per_page` i `total` iz odgovora liste (docs/api.md). */
export function Pagination({ page, perPage, total, onPageChange }) {
  const last = Math.ceil(total / perPage)
  if (last <= 1) return null

  return (
    <nav aria-label="Stranice" className="flex flex-wrap items-center justify-center gap-1">
      <Button
        variant="ghost"
        size="icon"
        aria-label="Prethodna stranica"
        disabled={page <= 1}
        onClick={() => onPageChange(page - 1)}
      >
        <ChevronLeft aria-hidden="true" />
      </Button>
      {visiblePages(page, last).map((value, index) =>
        value === null ? (
          <span key={`gap-${index}`} aria-hidden="true">
            …
          </span>
        ) : (
          <Button
            key={value}
            variant={value === page ? 'default' : 'ghost'}
            size="icon"
            aria-label={`Stranica ${value}`}
            aria-current={value === page ? 'page' : undefined}
            onClick={() => value !== page && onPageChange(value)}
          >
            {value}
          </Button>
        ),
      )}
      <Button
        variant="ghost"
        size="icon"
        aria-label="Sledeća stranica"
        disabled={page >= last}
        onClick={() => onPageChange(page + 1)}
      >
        <ChevronRight aria-hidden="true" />
      </Button>
    </nav>
  )
}
