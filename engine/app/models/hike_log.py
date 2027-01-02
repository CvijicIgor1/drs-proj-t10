from sqlalchemy import CheckConstraint, Index, func

from app.extensions import db
from app.models.enums import Weather, db_enum


class HikeLog(db.Model):
    """Zabeležen prelazak staze. Isti korisnik može više puta da pređe istu stazu.

    Da datum nije u budućnosti proverava servis (#19), a ne baza.
    """

    __tablename__ = "hike_logs"

    id = db.Column(db.Integer, primary_key=True)
    trail_id = db.Column(
        db.Integer, db.ForeignKey("trails.id", ondelete="CASCADE"), nullable=False
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    hiked_on = db.Column(db.Date, nullable=False)
    duration_min = db.Column(db.Integer, nullable=False)
    distance_km = db.Column(db.Numeric(6, 2), nullable=False)
    weather = db.Column(db_enum(Weather, "weather"), nullable=False)

    # Slika je opciona (public_id je potreban za brisanje sa Cloudinary-ja)
    image_url = db.Column(db.String(500))
    image_public_id = db.Column(db.String(255))

    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    user = db.relationship("User")
    trail = db.relationship("Trail")

    __table_args__ = (
        CheckConstraint("duration_min > 0", name="duration_positive"),
        CheckConstraint("distance_km > 0", name="distance_positive"),
        # Lista prelazaka po stazi i rekord (najkraće trajanje)
        Index("ix_hike_logs_trail_id_duration_min", "trail_id", "duration_min"),
    )
