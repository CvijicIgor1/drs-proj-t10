import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'

/** Otvara se i zatvara spolja: <Modal open={open} onClose={...} title="..."> */
export function Modal({ open, onClose, title, description, children, footer }) {
  // Radix traži opis ili izričito undefined.
  const noDescription = description ? {} : { 'aria-describedby': undefined }

  return (
    <Dialog open={open} onOpenChange={(next) => !next && onClose()}>
      <DialogContent {...noDescription}>
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          {description && <DialogDescription>{description}</DialogDescription>}
        </DialogHeader>
        {children}
        {footer && <DialogFooter>{footer}</DialogFooter>}
      </DialogContent>
    </Dialog>
  )
}
