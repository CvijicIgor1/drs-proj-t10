# API

Engine API koristi JSON za zahteve i odgovore. Trenutno je registrovana ruta
`GET /api/health`; ostala poglavlja opisuju zajedničke pomoćne funkcije za
rute koje primaju podatke, vraćaju liste ili prihvataju slike.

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
| 429 | `too_many_requests` | `Previše zahteva.` |
| 500 | `internal_error` | `Došlo je do greške na serveru.` |
| 503 | `service_unavailable` | `Neki servisi nisu dostupni.` (samo `/api/health`) |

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
