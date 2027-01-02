from sqlalchemy import Index, func

from app.extensions import db
from app.models.enums import NotificationType, db_enum


class Notification(db.Model):
    """Obaveštenje korisniku o novom prelasku ili nevremenu na stazi koju prati.

    Obaveštenje ostaje i kada se staza obriše (`trail_id` postaje NULL), pa
    poruka sadrži i naziv staze.
    """

    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    trail_id = db.Column(
        db.Integer, db.ForeignKey("trails.id", ondelete="SET NULL"), index=True
    )
    type = db.Column(db_enum(NotificationType, "notification_type"), nullable=False)
    message = db.Column(db.String(500), nullable=False)
    is_read = db.Column(db.Boolean, nullable=False, default=False, server_default="false")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())

    user = db.relationship("User")
    trail = db.relationship("Trail")

    __table_args__ = (
        # Lista i broj nepročitanih za korisnika
        Index("ix_notifications_user_id_is_read", "user_id", "is_read"),
    )
