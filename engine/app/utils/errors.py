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
            502: ("bad_gateway", "Spoljni servis nije dostupan."),
        }
        code, message = errors.get(
            error.code, ("http_error", "Zahtev nije uspeo.")
        )

        
        # Centralni handler uvek vraca fiksnu poruku po statusu, pa 401 „pogresan imejl ili lozinka“ i 429 sa retry_after ne bi mogli da prodju
        
        details = error.description if isinstance(error.description, dict) else {}
        error_body = {
            "code": code,
            "message": details.get("message", message),
            "fields": details.get("fields", {}),
        }

        response = error.get_response()
        if "retry_after" in details:
            error_body["retry_after"] = details["retry_after"]
            response.headers["Retry-After"] = str(details["retry_after"])
        response.data = current_app.json.dumps({"error": error_body})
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