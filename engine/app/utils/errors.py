from gevent.subprocess import value

from flask import current_app, jsonify
from werkzeug.exceptions import HTTPException
from marshmallow import ValidationError


def register_error_handlers(app):
    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        errors = {
            400: ("bad_request", "Neispravan zahtev."),
            401: ("unauthorized", "Niste prijavljeni."),
            403: ("forbidden", "Nemate pravo pristupa."),
            404: ("not_found", "Traženi resurs ne postoji."),
            405: ("method_not_allowed", "Metoda nije dozvoljena."),
            409: ("conflict", "Došlo je do konflikta."),
            413: ("payload_too_large", "Fajl je prevelik."),
            422: ("validation_error", "Podaci nisu ispravni."),
            429: ("too_many_requests", "Previše zahteva."),
            500: ("internal_error", "Došlo je do greške na serveru."),
        }
        code, message = errors.get(
            error.code, ("http_error", "Zahtev nije uspeo.")
        )

        response = error.get_response()
        response.data = current_app.json.dumps({
            "error": {"code": code, "message": message, "fields": {}}
        })
        response.content_type = "application/json"
        return response

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        current_app.logger.exception("Neočekivana greška: %s", error)
        return jsonify(error={
            "code": "internal_error",
            "message": "Došlo je do greške na serveru.",
            "fields": {},
        }), 500

    @app.errorhandler(ValidationError)
    def handle_validation_error(error):
        def format_messages(messages):
            if isinstance(messages, dict):
                return {
                    field: format_messages(value)
                    for field, value in messages.items()
                }
            if isinstance(messages, list):
                if all(isinstance(item, str) for item in messages):
                    return " ".join(messages)
                return [format_messages(item) for item in messages]
            return messages

        return jsonify(error={
            "code": "validation_error",
            "message": "Podaci nisu ispravni.",
            "fields": format_messages(error.messages),
        }), 422