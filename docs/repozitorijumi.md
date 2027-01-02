# Repozitorijumi

## Šta je repository pattern

Repozitorijum je klasa kroz koju ostatak aplikacije čita i upisuje jednu vrstu
podataka. Samo on zna kako izgledaju upiti ka bazi. Zahtev prolazi kroz tri sloja:

| Sloj | Zadatak | Ne radi |
| --- | --- | --- |
| Ruta (`routes/`) | Čita zahtev i vraća JSON | Ne sadrži pravila ni upite |
| Servis (`services/`) | Poslovna pravila i transakcija | Ne piše upite |
| Repozitorijum (`repositories/`) | Upiti ka bazi | Ne proverava prava i ne radi `commit` |

## Zašto ga koristimo

- Upit postoji na jednom mestu. Kad se promeni, ne tražimo ga po celom kodu.
- Servis se čita kao spisak pravila, bez SQLAlchemy detalja.
- Upiti se testiraju sami, nad pravim PostgreSQL-om, bez HTTP zahteva.
- Lakše se primeti da lista pravi poseban upit za svaku stavku, pa se povezani
  podaci učitavaju zajedno.

## Zašto repozitorijum ne radi `commit`

Jedna radnja često menja više tabela. Pri odobravanju zahteva menjaju se i zahtev
i uloga korisnika. Kada bi svaki repozitorijum sam potvrđivao svoju izmenu, greška
u drugom koraku ostavila bi prvi već sačuvan.

Zato repozitorijum radi samo `flush`: naredba se šalje bazi, pa su `id` i greške
ograničenja odmah poznati, ali izmena još može da se poništi. Servis odlučuje šta
čini celinu i potvrđuje je sa `with transaction():` iz `app/utils/db.py`. Ako
unutar bloka dođe do greške, poništava se sve.

## Zajedničke metode

Svaki repozitorijum nasleđuje `BaseRepository` (`repositories/base.py`):

| Metoda | Opis |
| --- | --- |
| `get(id)` | Red po primarnom ključu ili `None` |
| `add(entity)` | Dodaje objekat i radi `flush` |
| `delete(entity)` | Briše objekat i radi `flush` |
| `count()` | Ukupan broj redova |
| `paginate(stmt, page, per_page)` | Izvršava upit i vraća `Page` (`items`, `total`, `page`, `per_page`) |

## Spisak repozitorijuma

| Repozitorijum | Fajl | Posebne metode |
| --- | --- | --- |
| `UserRepository` | `users.py` | `get_by_email`, `email_exists`, `search`, `count_by_role` |
| `RoleRequestRepository` | `role_requests.py` | `get_pending_for_user`, `list_for_user`, `list_by_status`, `get_for_update` (zaključava red) |
| `MassifRepository` | `massif_repository.py` | `list_all`, `get_by_name` |
| `TrailRepository` | `trail_repository.py` | `get_details`, `search` (sa `TrailFilters` i sortiranjem), `replace_steps` |
| `RatingRepository` | `rating_repository.py` | `upsert`, `get_for_user`, `stats_for_trails`, `average_for_author` |
| `FavoriteRepository` | `user_trail_link_repository.py` | `link`, `unlink`, `is_linked`, `list_trails`, `counts_for_trails` |
| `FollowRepository` | `user_trail_link_repository.py` | `link`, `unlink`, `is_linked`, `list_trails`, `follower_ids`, `trails_with_followers` |
| `CommentRepository` | `comment_repository.py` | `list_for_trail`, `image_public_ids`, `image_public_ids_for_user` |
| `HikeLogRepository` | `hike_log_repository.py` | `list_for_trail`, `list_for_user`, `record_for_trail`, `highest_peak_for_user`, `most_visited_massif`, `image_public_ids_for_trail`, `image_public_ids_for_user` |
| `NotificationRepository` | `notification_repository.py` | `create_many` (jedan upit), `list_for_user`, `unread_count`, `get_for_user`, `mark_all_read` |

Pravila za dnevnik i obaveštenja (#42):

- `record_for_trail` je zapis sa najkraćim trajanjem, a pri istom vremenu onaj sa
  ranijim datumom. Računa se upitom, pa je tačan i posle izmene ili brisanja.
- `highest_peak_for_user` traži najviši vrh među stazama koje je korisnik
  **zabeležio** u dnevniku, a ne među onima koje je objavio.
- `most_visited_massif` vraća `(masiv, broj prelazaka)`; pri istom broju
  odlučuje naziv masiva.
- `get_for_user` vraća `None` i za tuđe obaveštenje, kao da ne postoji.

`FavoriteRepository` i `FollowRepository` dele metode iz
`UserTrailLinkRepository`, jer obe tabele imaju par (korisnik, staza) kao
primarni ključ. `TrailStep` nema svoj repozitorijum, jer deonica postoji samo kao
deo staze.

## Primer servisa

Uprošćen primer odobravanja zahteva za ulogu. Dve izmene su u istoj transakciji:

```python
from datetime import UTC, datetime

from flask import abort

from ..models.users import Role, RoleRequestStatus
from ..repositories.role_requests import RoleRequestRepository
from ..utils.db import transaction


class RoleRequestService:
    def __init__(self):
        self.requests = RoleRequestRepository()

    def approve(self, admin, request_id):
        with transaction():
            # Red je zaključan, pa dva administratora ne mogu istovremeno da odluče
            role_request = self.requests.get_for_update(request_id)
            if role_request is None:
                abort(404, description={"message": "Zahtev ne postoji."})
            if role_request.status != RoleRequestStatus.NA_CEKANJU:
                abort(409, description={"message": "O zahtevu je već odlučeno."})

            role_request.status = RoleRequestStatus.ODOBREN
            role_request.decided_by = admin.id
            role_request.decided_at = datetime.now(UTC)
            role_request.user.role = Role.AUTOR
        return role_request
```

Primer koji koristi svih osam repozitorijuma je `engine/app/seed.py`.

## Kad nedostaje upit

1. Dodaj metodu u odgovarajući repozitorijum, a ne upit u servis.
2. Napiši test u `engine/tests/`, sa `session` fixture-om i podacima iz
   `tests/factories.py`.
3. Ako upit vraća listu, učitaj povezane podatke u istom upitu (`joinedload`) i
   proveri broj upita pomoću `tests/query_count.py`.
4. Dopuni spisak u ovom dokumentu.
