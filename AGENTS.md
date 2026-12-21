# AGENTS.md

Uputstvo za AI agente (i ljude) koji rade na ovom repozitorijumu. Projekat je
timski studentski projekat iz predmeta DRS: aplikacija za planinare (staze,
ocene, komentari, dnevnik prelazaka, obaveštenja o nevremenu).

Zvanična specifikacija zadatka je u **`docs/specifikacija.pdf`** („Platforma
za razmenu planinarskih staza i uspona“, DRS 2026/2027). Ona je izvor istine
za funkcionalnosti, polja i bodovanje; issue-i je razrađuju.

Plan i redosled rada su u GitHub issue-ima: **#37** (ceo plan i tehničke
odluke) i **#45** (prva kontrolna tačka, podela po paketima A–D). Pre većeg
posla pročitaj odgovarajući issue i njegove acceptance criteria. Ako se
odluka iz #37 promeni, menja se tamo, a ne samo u kodu.

## Arhitektura (iz specifikacije)

Četiri komponente, svaka u svom Docker kontejneru: **Client**, **Engine**,
**Database** (PostgreSQL) i **Redis**. Vremenski API (Open-Meteo) je spoljni
servis, ne komponenta.

- Klijent razgovara **samo sa Engine-om** (REST + WebSocket). Klijent nikad ne
  poziva bazu, Redis ni vremenski API direktno.
- Engine je jedini koji pristupa bazi, Redis-u i vremenskom API-ju.
- Obavezno: relaciona baza preko ORM-a (SQLAlchemy), **nikako SQLite**;
  lozinke heširane; validacija i na klijentu i na serveru; virtuelno okruženje.
- Imejl, PDF izveštaj i periodična provera nevremena rade u **zasebnim
  procesima** (worker / multiprocessing), ne u HTTP zahtevu.
- Sva podešavanja (ključevi, URL-ovi, JWT secret, pragovi) su u environment
  promenljivama, ne u kodu. CORS dozvoljava samo URL klijenta.

## Redis: šta se tamo čuva

Svaki ključ mora imati **TTL** i jasnu strategiju invalidacije:

| Namena | Napomena iz specifikacije |
| --- | --- |
| Neuspešne prijave | posle 3 neuspeha blokada (`LOGIN_BLOCK_MINUTES`, podrazumevano 1 min, da se lako proveri), ključ sa TTL-om |
| Crna lista tokena | odjavljen JWT važi kao nevažeći do svog isteka |
| Popularne staze, top autori | invalidira se pri novoj oceni, novoj stazi, brisanju |
| Prognoza | ključ = koordinate zaokružene na 2 decimale; TTL ~30 min + rezervna kopija ~6 h; ne invalidira se ručno, osim kad se promene koordinate vrha |
| Circuit breaker | stanje u Redis-u da bude zajedničko za sve procese; zatvoren → otvoren (posle ~5 grešaka, ~60 s) → poluotvoren (jedan probni poziv) |
| Upozorenja o nevremenu | isto upozorenje za istu stazu šalje se samo jednom (ključ sa TTL-om) |

Poziv vremenskom API-ju uvek ima timeout. Nedostupan API ne sme da obori
stranicu staze: vrati rezervnu kopiju uz oznaku da možda nije aktuelna, ili
poruku da prognoza nije dostupna.

## Jezik

- Issue-i, PR-ovi, commit poruke, poruke grešaka za korisnika i dokumentacija
  pišu se na **srpskom, latinicom**.
- Nazivi u kodu (klase, funkcije, kolone, tabele) su na engleskom. Vrednosti
  enum-a su na srpskom bez dijakritika (`planinar`, `na_cekanju`, `kruzna`).

## Struktura

```
client/   React 19 + Vite, Tailwind CSS i shadcn/ui (JavaScript, bez TypeScript-a)
  src/
    api/           axios instanca (client.js), oblik greške (errors.js), token i pozivi
    components/    zajedničke komponente; components/ui/ su shadcn komponente
    features/      delovi jedne oblasti (npr. features/home)
    pages/         po jedna komponenta za svaku rutu
    context/ hooks/ utils/   context/ se pravi kad zatreba (#6)
    styles/        animacije i pomoćni shadcn CSS; boje su u index.css
    router.jsx     sve rute
engine/   Flask API (Python 3.12)
  app/
    models/        SQLAlchemy modeli; svaki novi model se uvozi u models/__init__.py
    repositories/  jedini sloj koji pravi upite ka bazi (BaseRepository u base.py)
    services/      poslovna logika; ovde se radi commit
    routes/        Flask blueprint-ovi, registruju se u routes/__init__.py pod /api
    schemas/       marshmallow šeme za ulaz i izlaz
    sockets/       Flask-SocketIO događaji
    utils/         errors.py, validation.py, pagination.py, db.py (transaction)
    workers/       pozadinski poslovi
  migrations/      Flask-Migrate (Alembic)
  tests/           pytest, nad pravim PostgreSQL-om
  wsgi.py, worker.py
docs/baza.md       ER dijagram, migracije i probni podaci
docs/repozitorijumi.md  spisak repozitorijuma i primer servisa
docs/api.md        opis API-ja (greške, paginacija, slanje slike)
docs/dizajn.md     dogovoren izgled klijenta, slike su u docs/dizajn/
docs/specifikacija.pdf  zvanična specifikacija zadatka
```

## Pokretanje

```bash
cp .env.example .env              # popuni vrednosti, nikad ne commituj .env
docker compose up --build         # client :5173, engine :5000/api/health
```

`docker-compose.override.yml` se učitava automatski i montira izvorni kod, pa
se izmene vide bez ponovnog build-a (Engine se tada pokreće kao `python wsgi.py`).

## Testovi i provera

Engine testovi traže PostgreSQL; SQLite nije podržan. `TEST_DATABASE_URL`
mora da pokazuje na posebnu bazu čije se ime završava na `_test`, jer fixture
briše i ponovo pravi sve tabele. Nikad ga ne usmeravaj na razvojnu bazu.

```bash
docker compose run --rm engine pytest        # iz korena projekta
# ili lokalno, iz engine/ sa aktiviranim venv-om i host-om localhost u TEST_DATABASE_URL:
python -m pytest
```

Klijent:

```bash
cd client && npm run lint && npm run build
```

Pre PR-a pokreni testove i lint za deo koji si menjao. Ne pokreći više
procesa testiranja istovremeno nad istom testnom bazom.

## Pravila za Engine

- **Repository pattern.** Upiti ka bazi (`select`, `session.execute`...)
  postoje samo u `repositories/`. Repozitorijum nasleđuje `BaseRepository`,
  radi `flush`, a **nikad `commit`**. Servis potvrđuje izmene kroz
  `with transaction():` iz `app/utils/db.py`. Posebne interfejse za
  repozitorijume ne pravimo.
- Rute su tanke: učitaju telo kroz `load_body(schema)`, pozovu servis i vrate
  JSON. Liste koriste `pagination_params()` i `page_to_dict()`.
- Greške se vraćaju preko `abort(...)` ili marshmallow `ValidationError`;
  centralni handler u `utils/errors.py` pravi oblik
  `{"error": {"code", "message", "fields"}}`. Ne pravi sopstveni format greške.
  Validacija je 422, neispravno telo 400, nepodržan tip 415.
- Validacija postoji i na serveru (marshmallow) i na klijentu.
- Enum kolone se prave preko `db_enum(...)` iz `models/enums.py`
  (ne-nativni enum sa CHECK ograničenjem). Nazive ograničenja određuje
  `naming_convention` u `extensions.py`, ne zadaji ih ručno bez razloga.
- Vremena su `DateTime(timezone=True)` u UTC. Email se normalizuje
  (`strip().lower()`). Lozinke se heširaju bcrypt-om (`User.set_password`).
- Novi model: dodaj ga u `models/__init__.py`, napravi migraciju
  (`flask db migrate`), pregledaj generisani fajl i dodaj testove.
  Pravila za migracije su u `docs/baza.md`.
- Konfiguracija ide kroz `Config` u `config.py` i promenljive iz `.env`;
  novu promenljivu dodaj i u `.env.example`. `create_app()` odbija start bez
  `SECRET_KEY`, `JWT_SECRET_KEY` i ispravnog `CLIENT_URL`. `CLIENT_URL` može
  biti jedna adresa ili više njih odvojenih zarezom; `*` nije dozvoljen.
- WebSocket: Flask-SocketIO sa `gevent`, Redis kao message queue između
  procesa. Pozadinski poslovi: RQ. Provera nevremena: `multiprocessing.Pool`.
  Slike: Cloudinary, u kontejneru se ništa ne čuva.
- Kada menjaš ili dodaješ rutu, ažuriraj `docs/api.md` i opis API-ja u issue-u,
  i javi onome ko radi drugu stranu.

## Pravila za testove

- Testovi koji pišu u bazu koriste `session` fixture; izmene se poništavaju
  posle svakog testa, i one potvrđene kroz `transaction()`.
- Podatke pravi preko `tests/factories.py` (`make_user`, ...), a nove fabrike
  dodaj tamo.
- Za proveru ograničenja u bazi koristi `with session.begin_nested():` oko
  dela koji treba da baci `IntegrityError`.
- Testovi bez baze (rute, konfiguracija) koriste `web_app` fixture.

## Pravila za klijent

- **Pre rada na izgledu pročitaj `docs/dizajn.md`** i pogledaj slike u
  `docs/dizajn/`: dogovorene boje, kartica staze, rasporedi stranica i
  animacije. Ne uvodi nov izgled bez dogovora sa timom.
- Klijent koristi relativne adrese ka API-ju; Vite (u razvoju) odnosno nginx
  prosleđuju zahteve Engine-u. Cilj Vite proxy-ja je `ENGINE_URL`, a
  `VITE_API_URL` ostaje prazan.
- Svi REST pozivi idu kroz `src/api/client.js`. Greška je uvek `ApiError` sa
  `code`, `message`, `fields`, `status` i `retryAfter`; prikazuje je
  `ErrorMessage`.
- Stilovi su Tailwind klase. Boje se koriste po nazivu iz `src/index.css`
  (`bg-primary`, `bg-kruzna`), ne kao heksadecimalne vrednosti. Sajt ima samo
  svetlu temu, a crvena se ne koristi (greške su `destructive`).
- Pre nove komponente pogledaj `components/` i primere na
  `/razvoj/komponente` (samo u razvoju). Nova shadcn komponenta:
  `npx shadcn@latest add <naziv>`, pa je prilagodi postojećima.
- Forme: `react-hook-form` + `zod`, sa `TextField`, `SelectField` i
  `ImagePicker`. Poruke: `toast` iz `sonner`.
- Animacije su CSS (`src/styles/animations.css`), bez dodatne biblioteke.
- Novi npm paket: posle izmene `package.json` pokreni
  `docker compose up --build -V`, jer je `node_modules` u posebnom volumenu.
- Prati ESLint konfiguraciju (`eslint.config.js`), uključujući pravila za hooks.

## Git i pull request-ovi

- Ne radi direktno na `main`. Grana: `feature/NN-kratak-opis`, gde je `NN`
  broj issue-a.
- Commit poruka: kratko, na srpskom, sa brojem issue-a, npr.
  `[03.3] Modeli Massif, Trail i TrailStep (#40)`.
- AI agenti se **ne dodaju kao koautori**: bez `Co-Authored-By` reda za
  agenta (Claude, Codex, Copilot...) u commit porukama. Autor commita je član
  tima koji ga šalje.
- Opis PR-a sadrži `Closes #broj`; ako issue ima više PR-ova, `Closes` ide
  samo u poslednji, a u ostale `Refs #broj`.
- Svaki PR pregleda bar još jedan član tima, prema acceptance criteria iz issue-a.
- Ne commituj `.env`, tajne, `engine/uploads/*`, `engine/reports/*` ni
  `node_modules`.

## Probni podaci

Na odbranu se dolazi sa pripremljenim podacima, pa komanda
`flask --app app seed` (`engine/app/seed.py`) treba da puni bazu podacima
za sve uloge (planinar, autor, administrator) i za sve funkcionalnosti.
Kad dodaješ novi model ili funkcionalnost, dopuni i seed.

## Tumačenja specifikacije

Dogovorena tumačenja nejasnih mesta su u #37 (odeljak „Kako smo protumačili
nejasna mesta u specifikaciji“), na primer: sve osim registracije i prijave
traži prijavljenog korisnika; ni administrator ne menja tuđu stazu; autor ne
ocenjuje svoju stazu. Drži se njih, a ako ti nešto deluje drugačije, pitaj
pre nego što implementiraš.
