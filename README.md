# drs-proj-t10

## Pokretanje
1. Kloniraj repo: `git clone https://github.com/CvijicIgor1/drs-proj-t10.git`
2. Uđi u folder: `cd drs-proj-t10`
3. Napravi `.env`: `cp .env.example .env` i popuni vrednosti
4. Pokreni: `docker compose up --build`
5. Upiši probne podatke: `docker compose exec engine flask --app app seed` (nalozi i lozinka se ispišu na kraju)

Klijent: http://localhost:5173
Engine: http://localhost:5000/api/health

## Virtuelno okruženje (rad bez Dockera, za Engine)
```
cd engine
python -m venv venv
venv\Scripts\activate      # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
```

## Pokretanje Engine testova

Engine testovi zahtevaju PostgreSQL; SQLite namerno nije podržan. Postavi
`TEST_DATABASE_URL` na posebnu PostgreSQL bazu čije se ime završava na `_test`
(u priloženom `.env.example` koristi se `planinarska_test`). Podešeni
PostgreSQL korisnik mora imati dozvolu za kreiranje baze ako ona još ne
postoji. Nikada ne usmeravaj `TEST_DATABASE_URL` na bazu koja sadrži razvojne
ili druge podatke: pre početka testova fixture briše i ponovo kreira sve tabele
registrovane u SQLAlchemy metapodacima, a po završetku testiranja ih ponovo
briše. Koristi isključivo testnu bazu čiji se podaci mogu obrisati.

Docker Compose očekuje lokalni `.env` fajl. Napravi ga na osnovu `.env.example`
i prilagodi pristupne podatke pre pokretanja komandi ispod; ne commituj stvarne
pristupne podatke.

Docker komande ispod pokreni iz korena projekta. Dva pokretanja testova
proveravaju ponovljivost, ali sama po sebi ne dokazuju izolaciju testova.
Nemoj istovremeno pokretati više procesa testiranja nad istom testnom bazom.
Testovi koji upisuju u bazu treba da koriste `session` fixture kako bi se
njihove izmene poništile nakon svakog testa, uključujući izmene potvrđene
pomoću `transaction()`.

```bash
docker compose build engine
docker compose run --rm engine pytest
docker compose run --rm engine pytest
```

Za lokalno pokretanje postavi host u `TEST_DATABASE_URL` na `localhost` umesto
imena Compose servisa `db`, a zatim pokreni testove iz foldera `engine` sa
aktiviranim virtuelnim okruženjem:

```bash
cd engine
python -m pytest
```