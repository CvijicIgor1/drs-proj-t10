from sqlalchemy import CheckConstraint, UniqueConstraint, func

from app.extensions import db

class Rating(db.Model):
    """Ocena staze od 1 do 5. Jedan korisnik ima najviše jednu ocenu po stazi."""

    __tablename__ = "ratings"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    trail_id = db.Column(
        db.Integer,
        db.ForeignKey("trails.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    value = db.Column(db.Integer, nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )

    user = db.relationship("User")
    trail = db.relationship("Trail")

    __table_args__ = (
        UniqueConstraint("user_id", "trail_id", name="uq_ratings_user_id_trail_id"),
        CheckConstraint("value BETWEEN 1 AND 5", name="value_range"),
    )

class Favorite(db.Model):
    """Staza u omiljenim. Par (korisnik, staza) je primarni ključ."""

    __tablename__ = "favorites"

    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    trail_id = db.Column(
        db.Integer, db.ForeignKey("trails.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())

    user = db.relationship("User")
    trail = db.relationship("Trail")

class Follow(db.Model):
    """Praćenje staze (obaveštenja o prelascima i nevremenu)."""

    __tablename__ = "follows"

    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    trail_id = db.Column(
        db.Integer,
        db.ForeignKey("trails.id", ondelete="CASCADE"),
        primary_key=True,
        index=True
    )
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    user = db.relationship("User")
    trail = db.relationship("Trail")

class Comment(db.Model):
    __tablename__ = "comments"

    id = db.Column(db.Integer, primary_key=True)
    trail_id = db.Column(
        db.Integer,
        db.ForeignKey("trails.id", ondelete="CASCADE"),
        nullable=False,
        index=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False)
    title = db.Column(db.String(120), nullable=False)
    body = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String(500))          # opciono
    image_public_id = db.Column(db.String(255))    # za brisanje sa Cloudinary-ja
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    user = db.relationship("User")
    trail = db.relationship("Trail")