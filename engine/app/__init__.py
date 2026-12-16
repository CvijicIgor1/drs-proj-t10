from flask import Flask, jsonify
from flask_cors import CORS

from .config import Config
from .extensions import db, migrate, jwt, socketio, mail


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

    @app.get("/api/health")
    def health():
        return jsonify(status="ok")

    # Ovde registrujes blueprint-ove:
    # from .routes.auth import auth_bp
    # app.register_blueprint(auth_bp, url_prefix="/api/auth")

    return app
