from flask import Flask
from flask_cors import CORS

from .config import Config
from .extensions import db, migrate, jwt, socketio, mail

from .routes import register_blueprints

from .utils.errors import register_error_handlers

def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    if overrides is not None:
        app.config.update(overrides)

    CORS(app, origins=[app.config["CLIENT_URL"]])

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    mail.init_app(app)
    socketio.init_app(
        app,
        cors_allowed_origins=app.config["CLIENT_URL"],
        message_queue=app.config["REDIS_URL"],
    )

    # Ovde se poziva funkcija za registrovanje blueprint-ova:
    register_blueprints(app)

    #registracija error handler-a
    register_error_handlers(app)

    return app
