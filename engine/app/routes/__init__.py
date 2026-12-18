from .health import health_bp


#ovde se registruju blueprint-ovi:
def register_blueprints(app):
    app.register_blueprint(health_bp, url_prefix="/api")