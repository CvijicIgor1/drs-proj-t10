"""Poslovna pravila za staze: vlasništvo, slike i transakcije.

Servis ne piše upite, to rade repozitorijumi.
"""
from flask import abort
from marshmallow import ValidationError

from ..models import Trail
from ..repositories.comment_repository import CommentRepository
from ..repositories.massif_repository import MassifRepository
from ..repositories.rating_repository import RatingRepository
from ..repositories.trail_repository import TrailRepository
from ..repositories.user_trail_link_repository import FavoriteRepository, FollowRepository
from ..utils.db import transaction
from . import storage, weather

# Polja koja se prepisuju iz validiranih podataka u model (deonice idu posebno)
_TRAIL_FIELDS = (
    "name", "massif_id", "trail_type", "difficulty", "length_km", "elevation_gain_m",
    "peak_elevation_m", "peak_lat", "peak_lon", "seasons", "start_time_of_day",
    "duration_min", "group_size_min", "group_size_max", "equipment", "is_marked",
    "has_water_source", "has_mountain_hut", "is_kid_friendly", "pets_allowed",
)


class TrailService:
    def __init__(self):
        self.trails = TrailRepository()
        self.massifs = MassifRepository()
        self.ratings = RatingRepository()
        self.favorites = FavoriteRepository()
        self.follows = FollowRepository()
        self.comments = CommentRepository()

    # --- čitanje ---

    def list_massifs(self):
        return self.massifs.list_all()

    def search(self, filters, sort, page, per_page):
        result = self.trails.search(filters, sort=sort, page=page, per_page=per_page)
        self.attach_stats(result.items)
        return result

    def get(self, trail_id, viewer=None):
        """Staza sa statistikom. Uz `viewer` dodaje i stanje za tog korisnika (#16)."""
        trail = self._find(trail_id)
        self.attach_stats([trail])
        if viewer is not None:
            self.attach_viewer(trail, viewer)
        return trail

    def get_owned(self, user, trail_id):
        """Staza koju sme da menja samo onaj ko ju je objavio. Ni administrator (#13)."""
        trail = self._find(trail_id)
        if trail.author_id != user.id:
            abort(403, description={
                "message": "Stazu može da menja samo autor koji ju je objavio.",
            })
        return trail

    def forecast(self, trail_id):
        """Prognoza za najvišu tačku staze. Nedostupan API ne menja status odgovora (#26)."""
        trail = self.trails.get(trail_id)
        if trail is None:
            abort(404, description={"message": "Staza ne postoji."})
        return weather.get_forecast(trail.peak_lat, trail.peak_lon)

    def attach_stats(self, trails):
        """Dodaje stazama prosek, broj ocena i broj omiljenih, jednim upitom po tabeli."""
        ids = [trail.id for trail in trails]
        ratings = self.ratings.stats_for_trails(ids)
        favorites = self.favorites.counts_for_trails(ids)
        for trail in trails:
            trail.rating_avg = self.round_average(ratings[trail.id]["average"])
            trail.rating_count = ratings[trail.id]["count"]
            trail.favorites_count = favorites[trail.id]

    def attach_viewer(self, trail, user):
        """Ocena prijavljenog korisnika i da li je staza u omiljenim i praćenim."""
        rating = self.ratings.get_for_user(user.id, trail.id)
        trail.viewer = {
            "rating": None if rating is None else rating.value,
            "is_favorite": self.favorites.is_linked(user.id, trail.id),
            "is_following": self.follows.is_linked(user.id, trail.id),
        }

    @staticmethod
    def round_average(average):
        """Prosek na dve decimale, ili None dok staza nema ocena."""
        return None if average is None else round(float(average), 2)

    # --- izmene ---

    def create(self, user, data, image):
        self._check_massif(data["massif_id"])

        url, public_id = storage.upload_image(image, storage.TRAILS_FOLDER)
        try:
            with transaction():
                trail = Trail(author_id=user.id, image_url=url, image_public_id=public_id)
                self._apply(trail, data)
                self.trails.add(trail)
                self.trails.replace_steps(trail, data["steps"])
        except Exception:
            # Upis nije uspeo, pa već otpremljena slika ne pripada nijednoj stazi
            storage.delete_image(public_id)
            raise
        return self.get(trail.id, viewer=user)

    def update(self, user, trail_id, data, image=None):
        trail = self.get_owned(user, trail_id)
        self._check_massif(data["massif_id"])

        old_public_id = trail.image_public_id
        old_peak = (trail.peak_lat, trail.peak_lon)
        new_url = new_public_id = None
        if image:
            new_url, new_public_id = storage.upload_image(image, storage.TRAILS_FOLDER)

        try:
            with transaction():
                self._apply(trail, data)
                if image:
                    trail.image_url, trail.image_public_id = new_url, new_public_id
                self.trails.replace_steps(trail, data["steps"])
        except Exception:
            storage.delete_image(new_public_id)
            raise

        # Stara slika se briše tek kada je nova sigurno sačuvana (#7, tačka 4)
        if image:
            storage.delete_image(old_public_id)
        # Druge koordinate vrha: keš prognoze za staro i novo mesto više ne važi (#26)
        new_peak = (trail.peak_lat, trail.peak_lon)
        if new_peak != old_peak:
            weather.invalidate(old_peak, new_peak)
        return self.get(trail_id, viewer=user)

    def delete(self, user, trail_id):
        trail = self.get_owned(user, trail_id)
        # Redove u bazi briše ON DELETE CASCADE, a slike moramo sami.
        # TODO(#19): dodati i slike prelazaka
        public_ids = [trail.image_public_id, *self.comments.image_public_ids(trail_id)]

        with transaction():
            self.trails.delete(trail)

        for public_id in public_ids:
            storage.delete_image(public_id)

    # --- pomoćne ---

    def _find(self, trail_id):
        trail = self.trails.get_details(trail_id)
        if trail is None:
            abort(404, description={"message": "Staza ne postoji."})
        return trail

    def _check_massif(self, massif_id):
        if self.massifs.get(massif_id) is None:
            raise ValidationError({"massif_id": ["Izabrani masiv ne postoji."]})

    @staticmethod
    def _apply(trail, data):
        for field in _TRAIL_FIELDS:
            setattr(trail, field, data[field])
