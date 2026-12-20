/** Znak bez imena. Ima boju teksta, a strana vrha u senci je ista boja, samo providnija. */
export function Logo({ size = 36 }) {
  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="currentColor"
      style={{ flex: 'none' }}
    >
      <path d="M27 9L2 55H24L33 37Z" />
      <path d="M27 9L33 37L24 55H52Z" opacity="0.55" />
      <path d="M47.6 29.5L43.7 36.5L53.8 55H62Z" />
    </svg>
  )
}
