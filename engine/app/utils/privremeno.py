"""PRIVREMENE ZAMENE dok se ne spoje #2 (Danko), #5 i #7 (Igor).

Imena i ponašanje prate opise iz njihovih issue-a. Kada se njihov kod spoji:
  - ApiError, load_body          -> iz #2 (format greške i validacija)
  - roles_required, current_user -> iz #5 (JWT i uloge)
  - upload_image, delete_image   -> iz #7 (services/storage.py)
promeniti importe u routes/trails.py i services/trail_service.py i obrisati ovaj fajl.
"""
import json
import logging
from functools import wraps

from flask import g, jsonify, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from marshmallow import ValidationError

from app.extensions import db

log = logging.getLogger(__name__)


# --- #2: greške i validacija ---

class ApiError(Exception):
    """Greška koja se vraća klijentu u dogovorenom formatu iz #2."""

    def __init__(self, status, code, message, fields=None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.fields = fields or {}


def api_error_response(err):
    body = {"error": {"code": err.code, "message": err.message}}
    if err.fields:
        body["error"]["fields"] = err.fields
    return jsonify(body), err.status


def _flatten(messages, prefix=""):
    """{"steps": {0: {"title": ["..."]}}} -> {"steps.0.title": "..."}"""
    flat = {}
    if isinstance(messages, dict):
        for key, value in messages.items():
            flat.update(_flatten(value, f"{prefix}{key}."))
    elif isinstance(messages, list) and messages and all(isinstance(m, str) for m in messages):
        flat[prefix.rstrip(".")] = messages[0]
    elif isinstance(messages, list):
        for i, value in enumerate(messages):
            flat.update(_flatten(value, f"{prefix}{i}."))
    else:
        flat[prefix.rstrip(".")] = str(messages)
    return flat


def validation_error(fields, message="Podaci nisu ispravni."):
    return ApiError(422, "validation_error", message, fields)


def load_body(schema):
    """Čita JSON ili multipart zahtev (polje `data` sa JSON tekstom) i validira ga šemom."""
    if request.mimetype == "multipart/form-data":
        raw = request.form.get("data")
        if raw is None:
            raise validation_error({"data": "Polje data je obavezno."})
        try:
            payload = json.loads(raw)
        except ValueError:
            raise ApiError(400, "bad_request", "Polje data nije ispravan JSON.")
    else:
        payload = request.get_json(silent=True)
        if payload is None:
            raise ApiError(400, "bad_request", "Telo zahteva nije ispravan JSON.")
    return load_data(schema, payload)


def load_data(schema, payload):
    try:
        return schema.load(payload)
    except ValidationError as e:
        raise validation_error(_flatten(e.messages))


# --- #5: prijava i uloge ---

def _load_user(user_id):
    user_model = db.Model.registry._class_registry.get("User")
    return db.session.get(user_model, int(user_id))


def roles_required(*roles):
    """Traži prijavljenog korisnika, a ako su navedene uloge, i jednu od njih (403)."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user = _load_user(get_jwt_identity())
            if user is None:
                raise ApiError(401, "unauthorized", "Niste prijavljeni.")
            if roles and user.role not in roles:
                raise ApiError(403, "forbidden", "Nemate pravo na ovu radnju.")
            g.current_user = user
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def current_user():
    return g.current_user


# --- #7: slike ---

def upload_image(file, folder):
    """Vraća (url, public_id). Zamena ne otprema ništa, samo vraća probnu sliku."""
    log.warning("privremeni upload_image: slika iz foldera %s nije otpremljena", folder)
    return "https://res.cloudinary.com/demo/image/upload/sample.jpg", None


def delete_image(public_id):
    if public_id:
        log.warning("privremeni delete_image: %s nije obrisana", public_id)
