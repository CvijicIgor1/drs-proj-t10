import { TriangleAlert } from 'lucide-react'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'

/** Prikaz greške iz api/client.js, sa dugmetom za novi pokušaj ako ima smisla. */
export function ErrorMessage({ error, title = 'Nešto nije uspelo', onRetry, retrying = false }) {
  return (
    <Alert variant="destructive">
      <TriangleAlert aria-hidden="true" />
      <AlertTitle>{title}</AlertTitle>
      <AlertDescription className="wrap-anywhere">{error.message}</AlertDescription>
      {onRetry && (
        <Button
          variant="outline"
          className="col-start-2 mt-2 w-fit"
          onClick={onRetry}
          loading={retrying}
        >
          Pokušaj ponovo
        </Button>
      )}
    </Alert>
  )
}
