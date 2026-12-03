import os
from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf import CSRFProtect

from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

ESTADO_COLOR = {"pendiente": "warning", "confirmado": "info",
                "realizado": "success", "cancelado": "danger"}


def create_app(config_class=Config):
    """Application factory: permite crear la app con distintas configuraciones."""
    app = Flask(__name__, template_folder="views", static_folder="static")
    app.config.from_object(config_class)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Inicia sesión para acceder a esta sección."
    login_manager.login_message_category = "warning"

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    app.jinja_env.globals["estado_color"] = lambda e: ESTADO_COLOR.get(e, "secondary")

    from app.controllers.auth import bp as auth_bp
    from app.controllers.main import bp as main_bp
    from app.controllers.productos import bp as productos_bp
    from app.controllers.eventos import bp as eventos_bp
    from app.controllers.fotos import bp as fotos_bp
    from app.controllers.fidelidad import bp as fidelidad_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(productos_bp, url_prefix="/productos")
    app.register_blueprint(eventos_bp, url_prefix="/eventos")
    app.register_blueprint(fotos_bp, url_prefix="/eventos")
    app.register_blueprint(fidelidad_bp, url_prefix="/fidelidad")

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("error.html", codigo=403, mensaje="No tienes permisos para acceder a este recurso."), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", codigo=404, mensaje="No encontramos lo que buscas."), 404

    @app.errorhandler(413)
    def too_large(e):
        return render_template("error.html", codigo=413, mensaje="El archivo es demasiado grande (máx. 40 MB por envío)."), 413

    from app.cli import register_cli
    register_cli(app)

    with app.app_context():
        db.create_all()

    return app
