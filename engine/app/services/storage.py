import io
import logging

import cloudinary
import cloudinary.uploader
from flask import abort
from PIL import Image, UnidentifiedImageError

logger = logging.getLogger(__name__)

AVATARS_FOLDER = "planinarska/avatars"
TRAILS_FOLDER = "planinarska/trails"
COMMENTS_FOLDER = "planinarska/comments"
LOGS_FOLDER = "planinarska/logs"

MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
TIMEOUT_SECONDS = 10


def _invalid_image(message):
    abort(422, description={
        "message": "Podaci nisu ispravni.",
        "fields": {"image": message},
    })


def validate_image(file):
    """Proverava sliku otvaranjem kroz Pillow i vraća njen sadržaj (bytes).

    Ekstenzija i Content-Type mogu da se lažiraju, pa se gleda stvarni format.
    """
    if file is None:
        _invalid_image("Slika je obavezna.")

    data = file.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        abort(413)
    if not data:
        _invalid_image("Fajl je prazan.")

    try:
        with Image.open(io.BytesIO(data)) as image:
            image_format = image.format
            image.verify()
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError,
            Image.DecompressionBombError):
        image_format = None

    if image_format not in ALLOWED_FORMATS:
        _invalid_image("Dozvoljene su slike u formatu JPEG, PNG i WebP.")

    return data


def upload_image(file, folder):
    """Otprema sliku na Cloudinary i vraća (url, public_id)."""
    data = validate_image(file)
    try:
        result = cloudinary.uploader.upload(
            io.BytesIO(data),
            folder=folder,
            resource_type="image",
            timeout=TIMEOUT_SECONDS,
        )
        return result["secure_url"], result["public_id"]
    except Exception:
        logger.exception("Otpremanje slike na Cloudinary nije uspelo")
        abort(502, description={
            "message": "Servis za slike trenutno nije dostupan. Pokušajte ponovo kasnije.",
        })


def delete_image(public_id):
    """Briše sliku sa Cloudinary-ja. Ne baca izuzetak: neuspeh se samo beleži u log."""
    if not public_id:
        return False
    try:
        result = cloudinary.uploader.destroy(
            public_id, invalidate=True, timeout=TIMEOUT_SECONDS
        )
        return result.get("result") == "ok"
    except Exception:
        logger.warning("Brisanje slike %s nije uspelo", public_id, exc_info=True)
        return False