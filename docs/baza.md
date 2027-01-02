# Baza i migracije

Šemu baze pravi Flask-Migrate (Alembic). Migracije su u
`engine/migrations/versions/`. Početna migracija pravi devet tabela i
upisuje početnu listu masiva. Druga migracija (#42) dodaje tabele dnevnika
prelazaka i obaveštenja.

## Automatsko pokretanje

Pri pokretanju servisa `engine`, `engine/docker-entrypoint.sh` prvo izvrši
`flask --app app db upgrade`, pa pokrene server. Ostali servisi čekaju da
Engine postane `healthy`. Jednokratne komande (`pytest`, `flask ...`) ne
pokreću migracije.

## Nova migracija

```bash
docker compose run --rm engine flask --app app db upgrade
docker compose run --rm engine flask --app app db migrate -m "kratak opis"
# pregledaj generisani fajl, pa ga primeni:
docker compose run --rm engine flask --app app db upgrade
docker compose run --rm engine flask --app app db check
```

Pri dodavanju nove tabele dopuni i skup `TABLES` u
`engine/tests/test_migrations.py`.

## Pravila

- Pre nove migracije povuci `main`.
- Ako se pojave dve paralelne migracije, spoji ih sa
  `flask --app app db merge heads`.
- Već spojenu migraciju ne menjaj, nego napravi novu.
- Alembic sam ne primećuje izmenu `CHECK` ograničenja. Zato i novu vrednost
  enum-a moraš ručno da dodaš u migraciju: obriši staro ograničenje i napravi
  novo. Ni `db check` ni testovi ne hvataju promenu sadržaja ograničenja.
- Ne uvozi modele aplikacije u migraciju, jer se menjaju, a stara migracija
  mora uvek da radi isto.

## ER dijagram

```mermaid
erDiagram
    users ||--o{ role_requests : "podnosi"
    users |o--o{ role_requests : "odlučuje"
    users ||--o{ trails : "objavljuje"
    massifs ||--o{ trails : "sadrži"
    trails ||--o{ trail_steps : "ima deonice"
    users ||--o{ ratings : "ocenjuje"
    trails ||--o{ ratings : "dobija"
    users ||--o{ favorites : "čuva"
    trails ||--o{ favorites : "u omiljenim"
    users ||--o{ follows : "prati"
    trails ||--o{ follows : "praćena"
    users ||--o{ comments : "piše"
    trails ||--o{ comments : "ima"
    users ||--o{ hike_logs : "beleži"
    trails ||--o{ hike_logs : "pređena"
    users ||--o{ notifications : "dobija"
    trails |o--o{ notifications : "o stazi"

    users {
        int id PK
        varchar first_name
        varchar last_name
        varchar email UK
        varchar password_hash
        date birth_date
        varchar gender "enum"
        varchar country
        varchar street
        varchar street_number
        varchar role "enum, podrazumevano planinar"
        varchar image_url "NULL"
        varchar image_public_id "NULL"
        timestamptz created_at
    }
    role_requests {
        int id PK
        int user_id FK
        varchar status "enum, podrazumevano na_cekanju"
        text rejection_reason "NULL"
        int decided_by FK "NULL"
        timestamptz decided_at "NULL"
        timestamptz created_at
    }
    massifs {
        int id PK
        varchar name UK
    }
    trails {
        int id PK
        int author_id FK
        int massif_id FK
        varchar name
        varchar trail_type "enum"
        varchar difficulty "enum"
        numeric length_km
        int elevation_gain_m
        int peak_elevation_m
        numeric peak_lat
        numeric peak_lon
        varchar_array seasons
        varchar start_time_of_day "enum"
        int duration_min
        int group_size_min
        int group_size_max
        varchar_array equipment
        varchar image_url
        varchar image_public_id "NULL"
        boolean is_marked
        boolean has_water_source
        boolean has_mountain_hut
        boolean is_kid_friendly
        boolean pets_allowed
        timestamptz created_at
        timestamptz updated_at
    }
    trail_steps {
        int id PK
        int trail_id FK
        int position
        varchar title
        text description
    }
    ratings {
        int id PK
        int user_id FK
        int trail_id FK
        int value "od 1 do 5"
        timestamptz created_at
        timestamptz updated_at
    }
    favorites {
        int user_id PK, FK
        int trail_id PK, FK
        timestamptz created_at
    }
    follows {
        int user_id PK, FK
        int trail_id PK, FK
        timestamptz created_at
    }
    comments {
        int id PK
        int trail_id FK
        int user_id FK
        varchar title
        text body
        varchar image_url "NULL"
        varchar image_public_id "NULL"
        timestamptz created_at
    }
    hike_logs {
        int id PK
        int trail_id FK
        int user_id FK
        date hiked_on
        int duration_min "veće od 0"
        numeric distance_km "veće od 0"
        varchar weather "enum"
        varchar image_url "NULL"
        varchar image_public_id "NULL"
        timestamptz created_at
        timestamptz updated_at
    }
    notifications {
        int id PK
        int user_id FK
        int trail_id FK "NULL"
        varchar type "enum"
        varchar message
        boolean is_read "podrazumevano false"
        timestamptz created_at
    }
```

Kolone bez oznake `NULL` su obavezne. Ako menjaš model, uz migraciju izmeni i
ovaj dijagram.

## Tabele

| Tabela | Šta čuva | Važna pravila |
| --- | --- | --- |
| `users` | Naloge i uloge | Imejl je jedinstven i čuva se malim slovima, a lozinka samo kao bcrypt heš |
| `role_requests` | Zahteve za ulogu autora | Korisnik ima najviše jedan zahtev na čekanju (delimični jedinstveni indeks) |
| `massifs` | Planinske masive | Jedinstven naziv; početnu listu upisuje prva migracija |
| `trails` | Staze | Koordinate, dužina, trajanje, veličina grupe i sezone imaju `CHECK` ograničenja |
| `trail_steps` | Deonice staze | Par (`trail_id`, `position`) je jedinstven, a redni broj počinje od 1 |
| `ratings` | Ocene od 1 do 5 | Jedna ocena po korisniku i stazi |
| `favorites` | Omiljene staze | Primarni ključ je par (`user_id`, `trail_id`) |
| `follows` | Praćenje staza zbog obaveštenja | Primarni ključ je par (`user_id`, `trail_id`) |
| `comments` | Komentare na stazama | Slika je opciona |
| `hike_logs` | Dnevnik prelazaka | Trajanje i distanca su veći od 0, a isti korisnik može više puta da zabeleži istu stazu; da datum nije u budućnosti proverava servis |
| `notifications` | Obaveštenja o novom prelasku i nevremenu | Poruka sadrži naziv staze, jer obaveštenje ostaje i kad se staza obriše |

Enum kolone su tekst sa `CHECK` ograničenjem, a ne PostgreSQL enum tip.

## Šta se dešava pri brisanju

Ova pravila sprovodi baza (`ON DELETE`), pa važe i kad se red obriše van aplikacije.

| Briše se | Posledica |
| --- | --- |
| Korisnik | Brišu se njegove staze, zahtevi za ulogu, ocene, omiljene, praćenja, komentari, prelasci i obaveštenja (`CASCADE`) |
| Administrator koji je odlučio o zahtevu | Zahtev ostaje, a `decided_by` postaje `NULL` (`SET NULL`) |
| Staza | Brišu se njene deonice, ocene, omiljene, praćenja, komentari i prelasci (`CASCADE`), a obaveštenja ostaju sa `trail_id` `NULL` (`SET NULL`) |
| Masiv | Brisanje nije moguće dok postoji staza u tom masivu |

Baza ne briše slike sa Cloudinary-ja. To radi servis, pomoću `image_public_id`.

## Probni podaci

```bash
docker compose exec engine flask --app app seed
```

Komanda upisuje administratora, dva autora, dva planinara i tri staze sa
deonicama, ocenama, omiljenim, praćenjima i komentarima, i po jedan zahtev za
ulogu na čekanju i odbijen. Dodaje i deset prelazaka u dnevnik i tri obaveštenja
pratiocima staza, tako da se vide rekord (i slučaj istog vremena na Crvenom čotu),
najviši osvojeni vrh na tuđoj stazi i najposećeniji masiv. Na kraju ispisuje
naloge i rezultate nekoliko upita.
Može da se pokrene više puta: dodaje samo ono što nedostaje i ne menja
postojeće naloge, staze i ocene.

Fotografije staza su sa Wikimedia Commons, sve pod licencom
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.sr):

- Midžor: [Ivan Medenica](https://commons.wikimedia.org/wiki/File:Mid%C5%BEor_Stara_planina.jpg)
- Fruška gora: [Goonie Bagheera](https://commons.wikimedia.org/wiki/File:Brdo_izmedju_Glavice_i_Bukovca_3.jpg)
- Rtanj: [Murder213pn](https://commons.wikimedia.org/wiki/File:Rtanj_sa_Tupiznice.jpg)

Podaci su u `engine/app/seed.py`. Podrazumevana lozinka je `Lozinka123`, a druga
se zadaje sa `--password`. Nalozi imaju javno poznatu lozinku, pa komandu ne
pokreći na javno dostupnom serveru.
