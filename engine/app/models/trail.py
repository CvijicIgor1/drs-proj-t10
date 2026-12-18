from sqlalchemy import CheckConstraint, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import ARRAY

from app.extensions import db
from app.models.enums import Difficulty, Season, TimeOfDay, TrailType, db_enum

_SEASON_VALUES = ", ".join(f"'{s.value}'" for s in Season)


class Trail(db.Model):
    """Planinarska staza sa svim poljima iz specifikacije."""

    __tablename__ = "trails"

    id = db.Column(db.Integer, primary_key=True)
    author_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    massif_id = db.Column(db.Integer, db.ForeignKey("massifs.id"), nullable=False, index=True)

    name = db.Column(db.String(200), nullable=False)
    trail_type = db.Column(db_enum(TrailType, "trail_type"), nullable=False)
    difficulty = db.Column(db_enum(Difficulty, "difficulty"), nullable=False)

    # Mere
    length_km = db.Column(db.Numeric(6, 2), nullable=False)
    elevation_gain_m = db.Column(db.Integer, nullable=False)
    peak_elevation_m = db.Column(db.Integer, nullable=False)

    # Koordinate najviše tačke, potrebne za prognozu
    peak_lat = db.Column(db.Numeric(9, 6), nullable=False)
    peak_lon = db.Column(db.Numeric(9, 6), nullable=False)

    # Preporuke
    seasons = db.Column(ARRAY(db.String(16)), nullable=False)
    start_time_of_day = db.Column(db_enum(TimeOfDay, "start_time_of_day"), nullable=False)
    duration_min = db.Column(db.Integer, nullable=False)
    group_size_min = db.Column(db.Integer, nullable=False)
    group_size_max = db.Column(db.Integer, nullable=False)
    equipment = db.Column(ARRAY(db.String(100)), nullable=False, default=list, server_default="{}")

    # Slika (public_id je potreban za brisanje sa Cloudinary-ja)
    image_url = db.Column(db.String(500), nullable=False)
    image_public_id = db.Column(db.String(255))

    # Dodatne oznake
    is_marked = db.Column(db.Boolean, nullable=False, default=False, server_default="false")
    has_water_source = db.Column(db.Boolean, nullable=False, default=False, server_default="false")
    has_mountain_hut = db.Column(db.Boolean, nullable=False, default=False, server_default="false")
    is_kid_friendly = db.Column(db.Boolean, nullable=False, default=False, server_default="false")
    pets_allowed = db.Column(db.Boolean, nullable=False, default=False, server_default="false")

    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Veze samo ka roditelju (pravilo iz #3), osim deonica, koje su u istom paketu
    author = db.relationship("User")
    massif = db.relationship("Massif")
    steps = db.relationship(
        "TrailStep",
        back_populates="trail",
        order_by="TrailStep.position",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    __table_args__ = (
        CheckConstraint("peak_lat BETWEEN -90 AND 90", name="peak_lat_range"),
        CheckConstraint("peak_lon BETWEEN -180 AND 180", name="peak_lon_range"),
        CheckConstraint("length_km > 0", name="length_positive"),
        CheckConstraint("duration_min > 0", name="duration_positive"),
        CheckConstraint("elevation_gain_m >= 0", name="elevation_gain_non_negative"),
        CheckConstraint("group_size_min >= 1", name="group_size_min_positive"),
        CheckConstraint("group_size_min <= group_size_max", name="group_size_order"),
        CheckConstraint(
            f"cardinality(seasons) >= 1 AND seasons <@ ARRAY[{_SEASON_VALUES}]::varchar[]",
            name="seasons_valid",
        ),
    )

    def __repr__(self):
        return f"<Trail {self.id} {self.name!r}>"


class TrailStep(db.Model):
    """Deonica staze. Postoji samo kao deo staze, pa nema svoj repozitorijum."""

    __tablename__ = "trail_steps"

    id = db.Column(db.Integer, primary_key=True)
    trail_id = db.Column(
        db.Integer, db.ForeignKey("trails.id", ondelete="CASCADE"), nullable=False
    )
    position = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)

    trail = db.relationship("Trail", back_populates="steps")

    __table_args__ = (
        UniqueConstraint("trail_id", "position", name="uq_trail_steps_trail_id_position"),
        CheckConstraint("position >= 1", name="position_positive"),
    )

    def __repr__(self):
        return f"<TrailStep trail={self.trail_id} #{self.position}>"
