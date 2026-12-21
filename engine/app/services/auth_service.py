import time

from flask import abort, current_app
from flask_jwt_extended import create_access_token
from sqlalchemy.exc import IntegrityError

from ..extensions import redis_client
from ..models.users import User
from ..repositories.users import UserRepository
from ..utils.db import transaction

MAX_FAILED_ATTEMPTS = 3
# Koliko dugo se pamte neuspesi. Trajanje blokade je LOGIN_BLOCK_SECONDS iz config-a.
FAILURE_WINDOW_SECONDS = 15 * 60


def register_user(data):
    users = UserRepository()
    email_taken = {
        "message": "Korisnik sa ovim imejlom već postoji.",
        "fields": {"email": "Imejl je već zauzet."},
    }

    if users.email_exists(data["email"]):
        abort(409, description=email_taken)

    values = {key: value for key, value in data.items() if key != "password"}
    user = User(**values)  # uloga je podrazumevano planinar naravno
    user.set_password(data["password"])

    try:
        with transaction():
            users.add(user)
    except IntegrityError:
        abort(409, description=email_taken)  # dva zahteva istovremeno
    return user


def _password_ok(user, password):
    # bcrypt 5 baca izuzetak za lozinku duzu od 72 bajta
    if len(password.encode("utf-8")) > 72:
        return False
    return user.check_password(password)


def _abort_blocked(seconds):
    abort(429, description={
        "message": "Previše neuspešnih pokušaja prijave. Pokušajte ponovo kasnije.",
        "retry_after": seconds,
    })


def login_user(email, password):
    email = email.strip().lower()
    fail_key = f"login:fail:{email}"
    block_key = f"login:block:{email}"

    remaining = redis_client.ttl(block_key)
    if remaining > 0:
        _abort_blocked(remaining)

    user = UserRepository().get_by_email(email)
    if user is None or not _password_ok(user, password):
        failures = redis_client.incr(fail_key)
        redis_client.expire(fail_key, FAILURE_WINDOW_SECONDS)
        if failures >= MAX_FAILED_ATTEMPTS:
            redis_client.delete(fail_key)
            block_seconds = current_app.config["LOGIN_BLOCK_SECONDS"]
            redis_client.set(block_key, 1, ex=block_seconds)
            _abort_blocked(block_seconds)
        # ista poruka za mail i lozinku da se ne bi otkrivalo koji je od njih pogresan
        abort(401, description={"message": "Pogrešan imejl ili lozinka."})

    redis_client.delete(fail_key)
    token = create_access_token(identity=str(user.id))
    return token, user


def logout(jti, expires_at):
    remaining = int(expires_at - time.time())
    if remaining > 0:
        redis_client.set(f"jwt:blacklist:{jti}", 1, ex=remaining)