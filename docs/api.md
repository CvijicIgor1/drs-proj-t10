# API

Engine API koristi JSON za zahteve i odgovore. Rute koje traže prijavu primaju
zaglavlje `Authorization: Bearer <access_token>`. Ostala poglavlja opisuju
zajedničke pomoćne funkcije za rute koje primaju podatke, vraćaju liste ili
prihvataju slike.

## Rute

### `GET /api/health`

Proverava da li su baza i Redis dostupni. Ne traži prijavu. Koristi je i
Docker healthcheck Engine kontejnera.

Sve u redu, HTTP `200`:

```json
{ "status": "ok" }
```

Neki servis nije dostupan, HTTP `503`. U `fields` su navedeni samo servisi koji
ne rade (`database`, `redis`). Detalji greške se ne vraćaju klijentu.

```json
{
  "error": {
    "code": "service_unavailable",
    "message": "Neki servisi nisu dostupni.",
    "fields": { "redis": "Nije dostupan." }
  }
}
```

### `POST /api/auth/register`

Pravi nalog. Ne traži prijavu. Nova uloga je uvek `planinar`; polje `role` iz
zahteva se ignoriše.

```json
{
  "first_name": "Ana",
  "last_name": "Anić",
  "email": "ana@example.com",
  "birth_date": "1995-05-17",
  "gender": "zenski",
  "country": "Srbija",
  "street": "Bulevar",
  "street_number": "12a",
  "password": "Lozinka123"
}
```

`gender` može biti `muski`, `zenski` ili `drugo`. Lozinka ima najmanje 8
karaktera i najviše 72 bajta (slova sa dijakriticima zauzimaju po dva).
Imejl se čuva malim slovima.

Uspeh, HTTP `201`: korisnik, bez lozinke.

```json
{
  "id": 1,
  "first_name": "Ana",
  "last_name": "Anić",
  "email": "ana@example.com",
  "birth_date": "1995-05-17",
  "gender": "zenski",
  "country": "Srbija",
  "street": "Bulevar",
  "street_number": "12a",
  "role": "planinar",
  "image_url": null,
  "created_at": "2026-12-20T09:30:00+00:00"
}
```

Greške: `422` za neispravna polja, `409` ako imejl već postoji.

### `POST /api/auth/login`

Prijava. Ne traži prijavu.

```json
{ "email": "ana@example.com", "password": "Lozinka123" }
```

Uspeh, HTTP `200`:

```json
{
  "access_token": "<jwt>",
  "user": { "id": 1, "email": "ana@example.com", "role": "planinar" }
}
```

Pogrešna lozinka i nepostojeći imejl vraćaju isti odgovor, HTTP `401`, da se ne
bi otkrivalo ko ima nalog. Ovaj `401` znači pogrešne podatke, a ne istekao token.

Posle tri neuspešna pokušaja prijava je blokirana 1 minut (i sa ispravnom
lozinkom). Trajanje se menja promenljivom `LOGIN_BLOCK_MINUTES`. Treći neuspeh i svaki pokušaj u toku blokade vraćaju HTTP `429`, sa
preostalim vremenom u sekundama u `retry_after` i u zaglavlju `Retry-After`:

```json
{
  "error": {
    "code": "too_many_requests",
    "message": "Previše neuspešnih pokušaja prijave. Pokušajte ponovo kasnije.",
    "fields": {},
    "retry_after": 60
  }
}
```

Uspešna prijava i blokada brišu brojač neuspeha, pa posle blokade korisnik opet
ima tri pokušaja.

### `POST /api/auth/logout`

Traži prijavu. Stavlja token na crnu listu do njegovog isteka. HTTP `204`, bez
tela. Posle toga isti token vraća `401`.

### `GET /api/users/me`

Traži prijavu. Vraća prijavljenog korisnika, istog oblika kao `register`.
Bez tokena, sa isteklim ili odjavljenim tokenom ili tokenom obrisanog korisnika
vraća `401` sa kodom `unauthorized`. Uloga se čita iz baze, ne iz tokena, pa
odobrena uloga važi odmah.

### `PATCH /api/users/me`

Traži prijavu. Menja podatke profila: `first_name`, `last_name`, `email`,
`birth_date`, `gender`, `country`, `street`, `street_number`. Sva polja su
opciona, menjaju se samo poslata. Polja `role` i `password` se ignorišu, pa
uloga ne može da se menja ovim putem. Imejl se čuva malim slovima.

```json
{ "first_name": "Jelena", "country": "Hrvatska" }
```

Uspeh, HTTP `200`: korisnik (isti oblik kao `GET /api/users/me`). Greške:
`422` za neispravna polja, `409` ako je imejl zauzet.

### `PUT /api/users/me/password`

Traži prijavu. Menja lozinku. Trenutna lozinka mora da bude ispravna.

```json
{ "current_password": "Lozinka123", "new_password": "NovaLozinka1" }
```

Uspeh, HTTP `204`, bez tela. Pogrešna trenutna lozinka vraća `422` sa greškom u
`fields.current_password` (ne `401`, jer `401` znači da token nije važeći).
Nova lozinka ima najmanje 8 karaktera i najviše 72 bajta.

### `PUT /api/users/me/avatar`

Traži prijavu. `multipart/form-data` sa slikom u polju `image` (JPEG, PNG ili
WebP do 5 MB). Uspeh, HTTP `200`: korisnik sa novim `image_url`. Stara slika se
briše sa Cloudinary-ja. Greške: `422` (nije slika ili nema polja `image`),
`413` (prevelika), `415` (telo nije `multipart/form-data`), `502` (Cloudinary
nije dostupan).

### `DELETE /api/users/me/avatar`

Traži prijavu. Uklanja sliku profila (`image_url` postaje `null`). HTTP `204`,
bez tela; isto važi i kad slike nema.

### `GET /api/massifs`

Traži prijavu. Vraća sve planinske masive po azbučnom redu naziva, bez
paginacije. Služi za padajuće liste u formi i filterima.

```json
{ "items": [{ "id": 1, "name": "Stara planina" }] }
```

### `GET /api/trails`

Traži prijavu. Lista staza sa paginacijom (v. poglavlje Paginacija). Svi
filteri su opcioni i mogu da se kombinuju, a prazan filter se ignoriše.

| Parametar | Značenje |
| --- | --- |
| `q` | Deo naziva staze, bez razlike između malih i velikih slova |
| `massif_id` | Masiv |
| `difficulty` | Težina, v. vrednosti kod `POST /api/trails` |
| `type` | Tip staze (polje `trail_type`) |
| `author_id` | Autor |
| `sort` | `newest` (podrazumevano), `name` ili `length` |

Primer: `GET /api/trails?massif_id=1&difficulty=laka&sort=name&page=1`.
Stavka liste:

```json
{
  "id": 7,
  "name": "Uspon na Midžor sa Babinog zuba",
  "massif": { "id": 1, "name": "Stara planina" },
  "author": { "id": 3, "first_name": "Ana", "last_name": "Anić", "image_url": null },
  "trail_type": "uspon_na_vrh",
  "difficulty": "zahtevna",
  "length_km": 14.5,
  "elevation_gain_m": 850,
  "peak_elevation_m": 2169,
  "duration_min": 390,
  "image_url": "https://...",
  "created_at": "2026-12-20T09:30:00+00:00",
  "rating_avg": 4.33,
  "rating_count": 3,
  "favorites_count": 2
}
```

`rating_avg` je zaokružen na dve decimale, a `null` je dok staza nema ocena.

Greške: `422` za neispravan filter ili sortiranje, `400` za neispravnu stranicu.

### `GET /api/trails/<id>`

Traži prijavu. Vraća celu stazu: sva polja iz liste i polja iz
`POST /api/trails`. Umesto `massif_id` vraća objekat `massif`, a svaka deonica
u `steps` ima i `position` (od 1). Ako staza ne postoji, vraća `404`.

Uz to vraća i `viewer`, stanje staze za prijavljenog korisnika. Lista staza
ga nema.

```json
"viewer": { "rating": 4, "is_favorite": true, "is_following": false }
```

`rating` je `null` dok korisnik nije ocenio stazu. Administrator dobija
`null` i `false`, jer ne ocenjuje, ne dodaje u omiljene i ne prati staze.

### `POST /api/trails`

Dodaje stazu. Dozvoljeno samo ulozi `autor`. Šalje se kao
`multipart/form-data` (v. poglavlje Slanje slike), a slika je obavezna.
Sadržaj polja `data`:

```json
{
  "name": "Uspon na Midžor sa Babinog zuba",
  "massif_id": 1,
  "trail_type": "uspon_na_vrh",
  "difficulty": "zahtevna",
  "length_km": 14.5,
  "elevation_gain_m": 850,
  "peak_elevation_m": 2169,
  "peak_lat": 43.3958,
  "peak_lon": 22.6767,
  "seasons": ["leto", "jesen"],
  "start_time_of_day": "rano_jutro",
  "duration_min": 390,
  "group_size_min": 2,
  "group_size_max": 8,
  "equipment": ["planinarske cipele", "štapovi"],
  "steps": [
    { "title": "Babin zub – Žarkova čuka", "description": "Markiranom stazom." }
  ],
  "is_marked": true,
  "has_water_source": false,
  "has_mountain_hut": true,
  "is_kid_friendly": false,
  "pets_allowed": true
}
```

| Polje | Pravilo |
| --- | --- |
| `name` | Najviše 200 karaktera |
| `trail_type` | `kruzna`, `jednosmerna`, `uspon_na_vrh`, `grebenska`, `uz_reku`, `ostalo` |
| `difficulty` | `laka`, `srednja`, `zahtevna` |
| `length_km` | Veće od 0, najviše 9999,99 |
| `elevation_gain_m` | Od 0 do 20000 |
| `peak_elevation_m` | Od 0 do 9000 |
| `peak_lat`, `peak_lon` | Od -90 do 90 i od -180 do 180 |
| `seasons` | Bar jedna: `prolece`, `leto`, `jesen`, `zima` |
| `start_time_of_day` | `rano_jutro`, `prepodne`, `popodne`, `vece` |
| `duration_min` | U minutima, veće od 0, najviše 14 dana |
| `group_size_min`, `group_size_max` | Od 1 do 500, „od“ nije veće od „do“ |
| `equipment` | Opciono, najviše 50 stavki do 100 karaktera |
| `steps` | Od 1 do 50 deonica; `title` do 200, `description` do 2000 karaktera |

Oznake `is_marked`, `has_water_source`, `has_mountain_hut`, `is_kid_friendly` i
`pets_allowed` su opcione i podrazumevano `false`. Ostala polja su obavezna, a
nepoznata se ignorišu. Autor je uvek prijavljeni korisnik.

Uspeh, HTTP `201`: staza kao u `GET /api/trails/<id>`, sa zaglavljem `Location`.

Greške: `403` ako uloga nije `autor`, `422` za neispravna polja, nepostojeći
masiv ili neispravnu sliku. Greške za sliku su u poglavlju Slike.

### `PUT /api/trails/<id>`

Menja celu stazu. Dozvoljeno samo autoru koji ju je objavio, ne i
administratoru. Prima isto telo kao `POST`, pa se šalju sva polja, a `steps`
zamenjuje sve postojeće deonice. Slika je opciona: bez nje ostaje stara, pa
telo može biti i običan JSON.

Uspeh, HTTP `200`: izmenjena staza. Greške: `403`, `404`, `422` i greške za sliku.

### `DELETE /api/trails/<id>`

Briše stazu i sve što joj pripada (deonice, komentare, ocene i omiljene),
zajedno sa slikama staze i komentara. Dozvoljeno samo autoru koji ju je objavio.

Uspeh, HTTP `204`, bez tela. Greške: `403` i `404`.

## Vremenska prognoza

### `GET /api/trails/<id>/weather`

Traži prijavu. Trenutni uslovi i prognoza za naredna tri dana za najvišu tačku
staze (`peak_lat`, `peak_lon`), sa Open-Meteo. Klijent nikada ne poziva
Open-Meteo direktno.

Ako staza postoji, odgovor je uvek HTTP `200`, i kada vremenski API nije
dostupan. Nepostojeća staza vraća `404`.

```json
{
  "status": "ok",
  "fetched_at": "2027-01-10T12:00:00Z",
  "current": {"temperature_c": -9.2, "wind_kmh": 8.7, "precipitation_mm": 0, "visibility_m": 66820, "weather_code": 2},
  "daily": [{"date": "2027-01-11", "temp_min_c": -7.5, "temp_max_c": -5.3, "precipitation_mm": 1.2, "wind_max_kmh": 18.8, "weather_code": 77}]
}
```

| `status` | Značenje |
| --- | --- |
| `ok` | Sveži podaci ili keš mlađi od 30 minuta |
| `stale` | API nije odgovorio, pa je vraćena rezervna kopija (najviše 6 sati stara) |
| `unavailable` | Nema podataka: `fetched_at` i `current` su `null`, a `daily` je prazna lista |

`fetched_at` je vreme kada su podaci stvarno preuzeti sa API-ja, pa uz `stale`
pokazuje koliko su stari. `daily` ima tačno tri dana, počev od sutrašnjeg.
`weather_code` je WMO kod koji vraća Open-Meteo.

Keš: ključ `weather:{lat}:{lon}` sa koordinatama zaokruženim na dve decimale i
TTL-om 30 minuta, i rezervna kopija `weather:backup:{lat}:{lon}` sa TTL-om 6
sati. API-ju se šalju tačne koordinate. Izmena koordinata vrha briše keš za
staro i novo mesto. Trajanje keša i timeout (3 s za povezivanje, 5 s za odgovor)
podešavaju se u `.env` (`WEATHER_*`). Worker (#29) koristi istu funkciju
`get_forecast(lat, lon)` iz `services/weather.py`, koja vraća i satnu prognozu
za naredna 24 sata (`hourly`).

## Ocene, omiljene staze i praćenje

Sve rute u ovom delu su dozvoljene planinaru i autoru. Administrator dobija
`403`, a ako staza ne postoji, odgovor je `404`. `PUT` i `DELETE` mogu da se
ponove bez greške i vraćaju novo stanje.

### `PUT /api/trails/<id>/rating`

Dodaje ocenu ili menja postojeću. Jedan korisnik ima jednu ocenu po stazi.
Telo je JSON:

```json
{ "value": 4 }
```

`value` je ceo broj od 1 do 5. Uspeh, HTTP `200`:

```json
{ "rating": 4, "rating_avg": 4.33, "rating_count": 3 }
```

Greške: `403` ako autor ocenjuje svoju stazu (proverava se pre ocene),
`422` za ocenu van opsega ili koja nije ceo broj (npr. `0`, `6`, `3.5`).

### `PUT /api/trails/<id>/favorite` i `DELETE /api/trails/<id>/favorite`

Dodaje stazu u omiljene, odnosno uklanja je. Autor može da doda i svoju
stazu. Uspeh, HTTP `200`:

```json
{ "is_favorite": true, "favorites_count": 2 }
```

### `PUT /api/trails/<id>/follow` i `DELETE /api/trails/<id>/follow`

Počinje ili prekida praćenje staze. Praćenje donosi obaveštenja o novim
prelascima i upozorenja o nevremenu. Uspeh, HTTP `200`:

```json
{ "is_following": true }
```

### `GET /api/users/me/favorites?page=&per_page=`

Moje omiljene staze, poslednje dodate prve. Stavke su iste kao u
`GET /api/trails`, uz paginaciju (v. poglavlje Paginacija).

### `GET /api/users/me/follows?page=&per_page=`

Staze koje pratim, u istom obliku kao omiljene.

## Komentari

### `GET /api/trails/<id>/comments?page=&per_page=`

Komentari staze, najnoviji prvi, uz paginaciju (v. poglavlje Paginacija).
Dozvoljeno svakom prijavljenom korisniku. Stavka:

```json
{
  "id": 7,
  "trail_id": 3,
  "title": "Odlična staza",
  "body": "Lepo obeležena, voda na pola puta.",
  "image_url": null,
  "created_at": "2026-12-22T10:15:00+00:00",
  "user": { "id": 5, "first_name": "Marko", "last_name": "Petrović", "image_url": null }
}
```

Uz komentar se vraćaju ime i slika korisnika, bez email-a. Greška: `404`
ako staza ne postoji.

### `POST /api/trails/<id>/comments`

Dodaje komentar. Dozvoljeno planinaru i autoru, i na sopstvenoj stazi;
administrator dobija `403`. Telo je JSON `{ "title", "body" }`, ili
`multipart/form-data` sa poljem `data` (isti JSON) i opcionom slikom `image`
(v. poglavlje Slanje slike). Slika se čuva u folderu `comments`.

- `title`: obavezan, najviše 120 karaktera
- `body`: obavezan, najviše 2000 karaktera

Razmaci na početku i kraju se uklanjaju pre provere, pa tekst samo od
razmaka vraća `422`. Uspeh, HTTP `201`, telo je komentar u obliku iz liste.
Greške: `404` (staza ne postoji, proverava se pre podataka), `422`,
`413` i `502` za sliku.

Posle upisa autoru staze odlazi imejl (kroz RQ red, pa nedostupan imejl
server ne utiče na odgovor) sa imenom korisnika, nazivom staze i linkom
`CLIENT_URL/staze/<id>` i celim tekstom komentara. HTML iz komentara se u
imejlu prikazuje kao običan tekst. Za komentar na sopstvenu stazu imejl se
ne šalje.

## Zahtevi za ulogu autora i administracija

### `POST /api/role-requests`

Traži prijavu korisnika sa ulogom `planinar`. Ne prima telo. Kreira zahtev na
čekanju i šalje administratorima Socket.IO događaj `role_request:new`. Uspeh,
HTTP `201`: zahtev. Ako korisnik već ima zahtev na čekanju, vraća `409`.

### `GET /api/role-requests/me`

Traži prijavu. Vraća sve zahteve trenutno prijavljenog korisnika, od najnovijeg
ka najstarijem.

### `GET /api/admin/role-requests?status=&page=&per_page=`

Samo administrator. Lista zahteva, od najnovijeg ka najstarijem, sa paginacijom.
`status` je opcioni filter:
`na_cekanju`, `odobren` ili `odbijen`. Bez filtera vraća sve zahteve.

### `POST /api/admin/role-requests/{id}/approve`

Samo administrator. Odobrava zahtev i odmah menja korisnikovu ulogu u `autor`.
Posle potvrde izmene šalje imejl korisniku i događaj `role_request:decided`.
Već rešen zahtev vraća `409`, a nepostojeći `404`.

### `POST /api/admin/role-requests/{id}/reject`

Samo administrator. Zahteva JSON telo sa obaveznim razlogom:

```json
{ "reason": "Potrebno je više zabeleženih uspona." }
```

Razlog ne sme biti prazan nakon uklanjanja razmaka i može imati najviše 1000
karaktera. Odbijanje šalje imejl sa razlogom i događaj `role_request:decided`.
Već rešen zahtev vraća `409`, a nepostojeći `404`.

### `GET /api/admin/users?q=&role=&page=&per_page=`

Samo administrator. Lista korisnika sa paginacijom. `q` pretražuje ime, prezime
i imejl, a `role` je opcioni filter: `planinar`, `autor` ili `administrator`.
Prazan `q` ili `role` se ignoriše.

### `DELETE /api/admin/users/{id}`

Samo administrator. Briše nalog i povezane podatke. Slike profila i staza
zakazuju se za brisanje sa Cloudinary-ja kroz RQ nakon potvrde brisanja. HTTP
`204`, bez tela. Administrator ne može da obriše sopstveni nalog (`409`), a
nepostojeći korisnik vraća `404`. Brišu se slike profila, staza koje je korisnik
objavio, njegovih komentara i komentara na njegovim stazama.

## Socket.IO događaji

| Događaj | Primalac | Podaci |
| --- | --- | --- |
| `role_request:new` | administratori | `id`, `user_id`, `first_name`, `last_name`, `status`, `created_at` |
| `role_request:decided` | korisnik koji je poslao zahtev | `id`, `status`, `reason` (`null` kod odobrenja) |

## Greške

Greške imaju isti JSON oblik:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Podaci nisu ispravni.",
    "fields": {
      "email": "Neispravan format."
    }
  }
}
```

`code` je stabilna mašinski čitljiva oznaka, `message` je opšti opis, a
`fields` sadrži greške po poljima kada su dostupne. Za HTTP greške bez grešaka
po poljima, `fields` je prazan objekat. Više poruka za isto polje spaja se u
jedan string, a greške u ugnježdenim objektima i listama (npr. deonice staze)
zadržavaju isti ugnježden oblik. Neočekivane greške se beleže na serveru,
a klijentu se vraća samo generička poruka.

| HTTP status | `code` | `message` |
| --- | --- | --- |
| 400 | `bad_request` | `Neispravan zahtev.` |
| 401 | `unauthorized` | `Niste prijavljeni.` |
| 403 | `forbidden` | `Nemate pravo pristupa.` |
| 404 | `not_found` | `Traženi resurs ne postoji.` |
| 405 | `method_not_allowed` | `Metoda nije dozvoljena.` |
| 409 | `conflict` | `Došlo je do konflikta.` |
| 413 | `payload_too_large` | `Fajl je prevelik.` |
| 415 | `http_error` | `Zahtev nije uspeo.` |
| 422 | `validation_error` | `Podaci nisu ispravni.` |
| 429 | `too_many_requests` | `Previše zahteva.` (uz `retry_after` u sekundama) |
| 500 | `internal_error` | `Došlo je do greške na serveru.` |
| 502 | `bad_gateway` | `Spoljni servis nije dostupan.` (npr. Cloudinary) |
| 503 | `service_unavailable` | `Neki servisi nisu dostupni.` (samo `/api/health`) |

Rute mogu da zamene `message` i `fields` i da dodaju `retry_after` kroz
`abort(status, description={...})`.

Greške validacije vraćaju HTTP `422`; neispravan JSON ili nedostajući/neispravan
`data` deo multipart zahteva vraća `400`. Nepodržan tip tela vraća `415`.

## Paginacija

Liste koje koriste pomoćne funkcije za paginaciju primaju query parametre
`page` i `per_page`:

| Parametar | Podrazumevano | Dozvoljene vrednosti |
| --- | --- | --- |
| `page` | `1` | Ceo broj veći ili jednak 1 |
| `per_page` | `20` | Ceo broj od 1 do 100, uključujući granice |

Primer zahteva:

```http
GET /api/items?page=2&per_page=10
```

Odgovor liste ima oblik:

```json
{
  "items": [
    { "id": 11, "name": "Primer" }
  ],
  "page": 2,
  "per_page": 10,
  "total": 31
}
```

`items` sadrži stavke te stranice, `total` je ukupan broj rezultata pre
paginacije, a `page` i `per_page` odražavaju tražene vrednosti. Neceo broj,
stranica manja od 1 ili veličina stranice van opsega vraća HTTP `400` sa
greškom `bad_request`.

## Slanje slike (`multipart/form-data`)

Za rute koje koriste `load_body`, telo može biti JSON (`application/json`) ili
`multipart/form-data`. Multipart zahtev mora da sadrži tekstualno polje `data`
sa JSON objektom koji se validira istom šemom kao JSON telo. Slika je opciona i
šalje se u delu `image`.

Primer:

```bash
curl -X POST http://localhost:5000/api/items \
  -F 'data={"name":"Primer"};type=application/json' \
  -F 'image=@./slika.png;type=image/png'
```

Oblik zahteva je:

```text
Content-Type: multipart/form-data

data: {"name":"Primer"}   (tekst koji sadrži JSON objekat)
image: slika.png            (opciono, binarni fajl)
```

`data` nedostaje ili nije ispravan JSON: HTTP `400`. Polja unutar JSON-a ne
prolaze šemu: HTTP `422`. Telo sa drugim tipom sadržaja, poput
`application/x-www-form-urlencoded`, vraća HTTP `415`. Prevelik zahtev može
vratiti HTTP `413` ako ga server ili konfiguracija ograniči.

Napomena: konkretna ruta određuje šemu, obaveznost i obradu polja, kao i šta se
dešava sa primljenom slikom. Zajednička funkcija samo parsira `data`, validira
ga prosleđenom Marshmallow šemom i vraća opcioni `image` fajl ruti.

## Slike

Slike se otpremaju na Cloudinary kroz `services/storage.py`; u kontejneru se
ništa ne čuva. Server otvara fajl kroz Pillow, pa ekstenzija i `Content-Type`
ne odlučuju. Dozvoljeni su JPEG, PNG i WebP do 5 MB, a ceo zahtev je ograničen
na 6 MB.

| Slučaj | HTTP | `code` |
| --- | --- | --- |
| Fajl nije slika ili je u drugom formatu, prazan je ili ga nema | `422` | `validation_error` (greška u `fields.image`) |
| Slika veća od 5 MB (ili zahtev veći od 6 MB) | `413` | `payload_too_large` |
| Cloudinary nije dostupan ili je istekao timeout (10 s) | `502` | `bad_gateway` |

Folderi: `planinarska/avatars`, `planinarska/trails`, `planinarska/comments`,
`planinarska/logs`.
