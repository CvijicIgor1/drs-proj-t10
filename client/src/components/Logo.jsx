const MOUNTAIN =
  'M8.5 58Q2.5 58 5.6 52.5L26.8 18.6Q30 13.6 33.2 18.6L41.6 32.2L44.6 28Q47.6 24 50.3 28.3L60.2 52.5Q62.3 58 56.5 58Z' +
  'M20 58C20 48 37 47.5 36 41.3C35 35.5 25.3 36.5 26.3 30C27 26 30 24.5 30 20C31.3 25 30.6 26.5 30.8 29.5C31.2 34 43.8 33.5 43.8 41.8C43.8 50 33.5 50 35 58Z'

/** Znak bez imena. Planina ima boju teksta, zastavica je uvek medno žuta. */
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
      <path d="M30 19V4.5" stroke="currentColor" strokeWidth="2.8" strokeLinecap="round" />
      <path d="M31.4 4L46 9.2L31.4 14.4Z" className="fill-accent" />
      <path d={MOUNTAIN} fillRule="evenodd" />
    </svg>
  )
}
