# Baza i migracije

Šemu baze pravi Flask-Migrate (Alembic). Migracije su u
`engine/migrations/versions/`. Početna migracija pravi svih devet tabela i
upisuje početnu listu masiva.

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
