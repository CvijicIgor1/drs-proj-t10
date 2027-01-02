from flask import Flask
from flask_cors import CORS
from .cli import create_admin, seed_command
from .utils.auth import register_jwt_callbacks
from .config import Config
from .extensions import db, migrate, jwt, socketio, mail

from . import models  # noqa: F401  (migracija vidi samo uvezene modele)
from .routes import register_blueprints
from .sockets import register_socket_events

from .utils.errors import register_error_handlers

def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    if overrides is not None:
        app.config.update(overrides)

    # Logovi iz app.* (npr. poziv vremenskog API-ja ili keš) idu kroz app.logger.
    app.logger.setLevel(app.config["LOG_LEVEL"])

    for key in ("SECRET_KEY", "JWT_SECRET_KEY"):
        value = app.config.get(key)
        if not isinstance(value, str) or not value.strip():
            raise RuntimeError(f"{key} nije podešen")

    client_origins = [
        origin.strip()
        for origin in app.config["CLIENT_URL"].split(",")
        if origin.strip()
    ]
    if not client_origins or "*" in client_origins:
        raise RuntimeError("CLIENT_URL mora sadržati dozvoljene adrese klijenata")

    CORS(app, origins=client_origins)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    register_jwt_callbacks()  
    mail.init_app(app)
    socketio.init_app(
        app,
        cors_allowed_origins=client_origins,
        message_queue=app.config["REDIS_URL"],
    )

    #Registracija dogadjaja za socketio se poziva ovde
    register_socket_events(socketio)

    # Ovde se poziva funkcija za registrovanje blueprint-ova:
    register_blueprints(app)

    #registracija error handler-a
    register_error_handlers(app)

    app.cli.add_command(create_admin)
    app.cli.add_command(seed_command)

    return app
