"""PRIVREMENA ZAMENA za servis za slike iz #7 (Igor).

Kada se spoji `services/storage.py`, promeniti import u services/trail_service.py
i obrisati ovaj fajl. Imena i povratne vrednosti su iste kao u opisu #7.
"""
import logging

logger = logging.getLogger(__name__)


def upload_image(file, folder):
    """Vraća (url, public_id). Zamena ne otprema ništa, samo vraća probnu sliku."""
    logger.warning("Privremeni upload_image: slika za %s nije otpremljena", folder)
    return "https://res.cloudinary.com/demo/image/upload/sample.jpg", None


def delete_image(public_id):
    logger.warning("Privremeni delete_image: %s nije obrisana", public_id)
