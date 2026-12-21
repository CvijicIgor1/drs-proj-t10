import io
import logging

import cloudinary
import cloudinary.uploader
from flask import abort
from PIL import Image, UnidentifiedImageError
from rq import Queue

from ..extensions import rq_redis

logger = logging.getLogger(__name__)

AVATARS_FOLDER = "planinarska/avatars"
TRAILS_FOLDER = "planinarska/trails"
COMMENTS_FOLDER = "planinarska/comments"
LOGS_FOLDER = "planinarska/logs"

MAX_IMAGE_BYTES = 5 * 1024 * 1024
# MPO je JPEG sa više slika u fajlu, tako snimaju neki telefoni i kamere
JPEG_FORMATS = {"JPEG", "MPO"}
ALLOWED_FORMATS = JPEG_FORMATS | {"PNG", "WEBP"}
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
        if image_format in JPEG_FORMATS:
            # verify() ne otkriva presečen JPEG, pa se slika i dekodira;
            # draft() je dekodira umanjenu, da velika fotografija ne troši memoriju
            with Image.open(io.BytesIO(data)) as image:
                image.draft(None, (1, 1))
                image.load()
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError,
            Image.DecompressionBombError):
        image_format = None

    if image_format not in ALLOWED_FORMATS:
        _invalid_image("Slika mora biti ispravan JPEG, PNG ili WebP fajl.")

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
    except Exception:
        logger.warning("Brisanje slike %s nije uspelo", public_id, exc_info=True)
        return False

    if result.get("result") != "ok":
        logger.warning("Brisanje slike %s nije uspelo: %s", public_id, result)
        return False
    return True


def delete_images_job(public_ids):
    """RQ posao za brisanje slika nakon uspešnog brisanja naloga."""
    for public_id in public_ids:
        delete_image(public_id)


def enqueue_image_deletions(public_ids):
    public_ids = list(dict.fromkeys(public_id for public_id in public_ids if public_id))
    if not public_ids:
        return None

    try:
        queue = Queue("cleanup", connection=rq_redis)
        return queue.enqueue(delete_images_job, public_ids)
    except Exception:
        logger.exception("Nije moguće staviti brisanje slika u RQ red")
        return None
