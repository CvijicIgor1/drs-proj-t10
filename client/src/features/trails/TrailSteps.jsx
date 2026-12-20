/** Deonice po redu; linija između brojeva se popunjava dok se skroluje. */
export function TrailSteps({ steps }) {
  return (
    <ol>
      {steps.map((step) => (
        <li key={step.position} className="group relative flex gap-5 pb-8 last:pb-0">
          <span
            aria-hidden="true"
            className="absolute top-12 bottom-1 left-5 w-1 overflow-clip rounded-full bg-border group-last:hidden"
          >
            <span className="fill-on-scroll block size-full rounded-full bg-primary" />
          </span>
          <span
            aria-hidden="true"
            className="grid size-11 shrink-0 place-items-center rounded-full bg-primary font-extrabold text-primary-foreground"
          >
            {step.position}
          </span>
          <div className="min-w-0 pt-2 wrap-anywhere">
            <h3 className="text-lg font-bold">{step.title}</h3>
            <p className="mt-1 whitespace-pre-line text-muted-foreground">{step.description}</p>
          </div>
        </li>
      ))}
    </ol>
  )
}
