import { Logo } from './Logo'

export function Footer() {
  return (
    <footer className="bg-primary-dark text-[15px] text-secondary">
      <div className="page-width flex flex-wrap items-center justify-between gap-x-8 gap-y-3 py-7">
        <span className="flex items-center gap-2.5 font-extrabold text-white">
          <Logo size={34} />
          Planinarske staze
        </span>
        {/* Licenca traži da autor, izvor i licenca budu navedeni. */}
        <p>
          Fotografija šume:{' '}
          <a
            className="underline"
            href="https://commons.wikimedia.org/wiki/File:Waldweg_Richtung_Teichstein-hintere_S%C3%A4chsische_Schweiz.jpg"
          >
            KatrinS83, Wikimedia Commons
          </a>
          ,{' '}
          <a className="underline" href="https://creativecommons.org/licenses/by-sa/3.0/deed.sr">
            CC BY-SA 3.0
          </a>
          , prilagođena.
        </p>
      </div>
    </footer>
  )
}
