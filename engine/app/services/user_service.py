from flask import abort
from sqlalchemy.exc import IntegrityError

from ..repositories.users import UserRepository
from ..utils.db import transaction
from . import storage


def _email_taken():
    abort(409, description={
        "message": "Korisnik sa ovim imejlom već postoji.",
        "fields": {"email": "Imejl je već zauzet."},
    })


def update_profile(user, data):
    users = UserRepository()
    email = data.get("email")
    if email is not None and users.email_exists(email, exclude_id=user.id):
        _email_taken()

    try:
        with transaction():
            for field, value in data.items():
                setattr(user, field, value)
    except IntegrityError:
        _email_taken()  # dva zahteva istovremeno
    return user


def change_password(user, current_password, new_password):
    # bcrypt 5 baca izuzetak za lozinku dužu od 72 bajta
    if len(current_password.encode("utf-8")) > 72 or not user.check_password(current_password):
        abort(422, description={
            "message": "Podaci nisu ispravni.",
            "fields": {"current_password": "Trenutna lozinka nije ispravna."},
        })

    with transaction():
        user.set_password(new_password)


def set_avatar(user, file):
    old_public_id = user.image_public_id
    new_url, new_public_id = storage.upload_image(file, storage.AVATARS_FOLDER)

    try:
        with transaction():
            user.image_url = new_url
            user.image_public_id = new_public_id
    except Exception:
        storage.delete_image(new_public_id)  # upis nije uspeo, nova slika ne sme da ostane
        raise

    storage.delete_image(old_public_id)  # ako ne uspe, samo se beleži u log
    return user


def remove_avatar(user):
    old_public_id = user.image_public_id
    with transaction():
        user.image_url = None
        user.image_public_id = None
    storage.delete_image(old_public_id)