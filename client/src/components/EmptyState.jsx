import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from '@/components/ui/empty'
import { Logo } from './Logo'

/** Kada nema šta da se prikaže; `children` je dugme za sledeći korak. */
export function EmptyState({ title, description, children }) {
  return (
    <Empty>
      <EmptyHeader>
        <EmptyMedia className="text-primary">
          <Logo size={64} />
        </EmptyMedia>
        <EmptyTitle>{title}</EmptyTitle>
        {description && <EmptyDescription>{description}</EmptyDescription>}
      </EmptyHeader>
      {children && <EmptyContent>{children}</EmptyContent>}
    </Empty>
  )
}
