"""Poslovna pravila za staze: vlasništvo, slike i transakcije.

Servis ne piše upite (to rade repozitorijumi) i ne zna za HTTP zahtev,
samo baca ApiError koji ruta pretvara u odgovor.
"""
import logging

from app.models import Trail
from app.repositories.massif_repository import MassifRepository
from app.repositories.trail_repository import TrailRepository
from app.utils.db import transaction
from app.utils.privremeno import ApiError, delete_image, upload_image, validation_error

log = logging.getLogger(__name__)

TRAIL_IMAGE_FOLDER = "planinarska/trails"

# Polja koja se prepisuju iz validiranih podataka u model (deonice idu posebno)
_TRAIL_FIELDS = (
    "name", "massif_id", "trail_type", "difficulty", "length_km", "elevation_gain_m",
    "peak_elevation_m", "peak_lat", "peak_lon", "seasons", "start_time_of_day",
    "duration_min", "group_size_min", "group_size_max", "equipment", "is_marked",
    "has_water_source", "has_mountain_hut", "is_kid_friendly", "pets_allowed",
)


class TrailService:
    def __init__(self, trails=None, massifs=None):
        self.trails = trails or TrailRepository()
        self.massifs = massifs or MassifRepository()

    # --- čitanje ---

    def list_massifs(self):
        return self.massifs.list_all()

    def search(self, filters, sort, page, per_page):
        return self.trails.search(filters, sort=sort, page=page, per_page=per_page)

    def get(self, trail_id):
        trail = self.trails.get_details(trail_id)
        if trail is None:
            raise ApiError(404, "not_found", "Staza ne postoji.")
        return trail

    def stats_for(self, trails):
        """Prosečna ocena, broj ocena i broj omiljenih po stazi, za celu listu odjednom.

        TODO(#16): kada Milan spoji RatingRepository.stats_for_trails i
        FavoriteRepository.counts_for_trails, pozvati ih ovde (po jedan upit za celu listu).
        """
        return {t.id: {"rating_avg": None, "rating_count": 0, "favorites_count": 0}
                for t in trails}

    # --- izmene ---

    def create(self, user, data, image):
        if image is None:
            raise validation_error({"image": "Slika je obavezna."})
        self._check_massif(data["massif_id"])

        url, public_id = upload_image(image, TRAIL_IMAGE_FOLDER)
        try:
            with transaction():
                trail = Trail(author_id=user.id, image_url=url, image_public_id=public_id)
                self._apply(trail, data)
                self.trails.add(trail)
                self.trails.replace_steps(trail, data["steps"])
        except Exception:
            # Upis nije uspeo, pa slika koja je već otpremljena ne treba nikome
            delete_image(public_id)
            raise
        return self.get(trail.id)

    def update(self, user, trail_id, data, image=None):
        trail = self.get_owned(user, trail_id)
        self._check_massif(data["massif_id"])

        old_public_id = trail.image_public_id
        new_url = new_public_id = None
        if image is not None:
            new_url, new_public_id = upload_image(image, TRAIL_IMAGE_FOLDER)

        try:
            with transaction():
                self._apply(trail, data)
                if image is not None:
                    trail.image_url, trail.image_public_id = new_url, new_public_id
                self.trails.replace_steps(trail, data["steps"])
        except Exception:
            if image is not None:
                delete_image(new_public_id)
            raise

        # Stara slika se briše tek kada je nova sigurno sačuvana (#7, tačka 4)
        if image is not None:
            self._delete_image_quietly(old_public_id)
        return self.get(trail.id)

    def delete(self, user, trail_id):
        trail = self.get_owned(user, trail_id)
        # TODO(#17, #19): dodati slike komentara i prelazaka ove staze
        public_ids = [trail.image_public_id]

        with transaction():
            self.trails.delete(trail)

        for public_id in public_ids:
            self._delete_image_quietly(public_id)

    # --- pomoćne ---

    def get_owned(self, user, trail_id):
        """Staza koju sme da menja samo onaj ko ju je objavio. Ni administrator (#13)."""
        trail = self.trails.get_details(trail_id)
        if trail is None:
            raise ApiError(404, "not_found", "Staza ne postoji.")
        if trail.author_id != user.id:
            raise ApiError(403, "forbidden", "Stazu može da menja samo autor koji ju je objavio.")
        return trail

    def _check_massif(self, massif_id):
        if self.massifs.get(massif_id) is None:
            raise validation_error({"massif_id": "Izabrani masiv ne postoji."})

    @staticmethod
    def _apply(trail, data):
        for field in _TRAIL_FIELDS:
            # Liste se dodeljuju kao nove, jer SQLAlchemy ne primećuje izmenu postojeće
            value = data[field]
            setattr(trail, field, list(value) if isinstance(value, list) else value)

    @staticmethod
    def _delete_image_quietly(public_id):
        if not public_id:
            return
        try:
            delete_image(public_id)
        except Exception:
            log.exception("Brisanje slike %s nije uspelo", public_id)
