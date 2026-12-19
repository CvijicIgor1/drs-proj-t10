# Klijent

React 19 + Vite, Tailwind CSS i shadcn/ui. Pravila i struktura foldera su u
[AGENTS.md](../AGENTS.md), dogovoren izgled u
[docs/dizajn.md](../docs/dizajn.md), a opis API-ja u
[docs/api.md](../docs/api.md).

## Pokretanje

Iz korena projekta, zajedno sa Engine-om:

```bash
docker compose up --build -V
```

Aplikacija je na http://localhost:5173. `-V` je potreban kad se promene npm
paketi, jer je `node_modules` u posebnom Docker volumenu.

Bez Docker-a za klijent (Engine radi na portu 5000):

```bash
npm install
npm run dev
```

`VITE_API_URL` ostaje prazan: klijent šalje zahteve na relativne adrese, a Vite
ih prosleđuje na `ENGINE_URL`.

## Korisno

- `npm run lint` i `npm run build` moraju da prođu pre PR-a.
- `/razvoj/komponente` prikazuje primere zajedničkih komponenti (samo u razvoju).
- Nova stranica: komponenta u `src/pages`, pa u `src/router.jsx` zameni
  `PlaceholderPage`.

## Fotografije

`src/features/home/forest.webp`: KatrinS83,
[Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Waldweg_Richtung_Teichstein-hintere_S%C3%A4chsische_Schweiz.jpg),
CC BY-SA 3.0, smanjena i pretvorena u WebP. Autor mora da ostane naveden u
podnožju.
