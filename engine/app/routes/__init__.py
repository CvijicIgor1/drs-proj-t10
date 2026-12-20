from .auth import auth_bp
from .health import health_bp
from .trails import trails_bp
from .users import users_bp


#ovde se registruju blueprint-ovi:
def register_blueprints(app):
    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(auth_bp, url_prefix="/api")
    app.register_blueprint(users_bp, url_prefix="/api")
    app.register_blueprint(trails_bp, url_prefix="/api")
