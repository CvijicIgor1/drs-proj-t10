"""Ocene, omiljene staze i praćenje (#16).

Sve radnje mogu da se ponove bez greške i vraćaju novo stanje staze, da bi
klijent posle zahteva mogao da prikaže tačan prosek i brojeve.
"""
from flask import abort

from ..repositories.rating_repository import RatingRepository
from ..repositories.trail_repository import TrailRepository
from ..repositories.user_trail_link_repository import FavoriteRepository, FollowRepository
from ..utils.db import transaction
from .trail_service import TrailService


class TrailInteractionService:
    def __init__(self):
        self.trails = TrailRepository()
        self.ratings = RatingRepository()
        self.favorites = FavoriteRepository()
        self.follows = FollowRepository()

    # --- provere ---

    def get_trail(self, trail_id):
        trail = self.trails.get(trail_id)
        if trail is None:
            abort(404, description={"message": "Staza ne postoji."})
        return trail

    def check_can_rate(self, user, trail_id):
        """Stazu ocenjuju ostali korisnici, ne autor koji ju je objavio (#37)."""
        trail = self.get_trail(trail_id)
        if trail.author_id == user.id:
            abort(403, description={"message": "Ne možete da ocenite svoju stazu."})
        return trail

    # --- ocena ---

    def rate(self, user, trail_id, value):
        self.check_can_rate(user, trail_id)
        with transaction():
            self.ratings.upsert(user.id, trail_id, value)
        stats = self.ratings.stats_for_trails([trail_id])[trail_id]
        return {
            "rating": value,
            "rating_avg": TrailService.round_average(stats["average"]),
            "rating_count": stats["count"],
        }

    # --- omiljene ---

    def set_favorite(self, user, trail_id, is_favorite):
        self.get_trail(trail_id)
        with transaction():
            if is_favorite:
                self.favorites.link(user.id, trail_id)
            else:
                self.favorites.unlink(user.id, trail_id)
        return {
            "is_favorite": is_favorite,
            "favorites_count": self.favorites.counts_for_trails([trail_id])[trail_id],
        }

    def list_favorites(self, user, page, per_page):
        return self._with_stats(self.favorites.list_trails(user.id, page, per_page))

    # --- praćenje ---

    def set_follow(self, user, trail_id, is_following):
        self.get_trail(trail_id)
        with transaction():
            if is_following:
                self.follows.link(user.id, trail_id)
            else:
                self.follows.unlink(user.id, trail_id)
        return {"is_following": is_following}

    def list_follows(self, user, page, per_page):
        return self._with_stats(self.follows.list_trails(user.id, page, per_page))

    # --- pomoćne ---

    @staticmethod
    def _with_stats(result):
        TrailService().attach_stats(result.items)
        return result
