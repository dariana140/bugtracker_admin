# app.py — точка входа: создаёт приложение, подключает расширения, ошибки и журнал
import logging
import os
from logging.handlers import RotatingFileHandler

from flask import Flask, render_template
from flask_wtf.csrf import CSRFError

from config import Config


def setup_logging():
    """Журнал действий администратора пишется в logs/admin.log."""
    os.makedirs("logs", exist_ok=True)
    logger = logging.getLogger("admin_actions")
    if logger.handlers:
        return
    handler = RotatingFileHandler("logs/admin.log", maxBytes=1_000_000,
                                  backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)


def create_app():
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.config.from_object(Config)
    setup_logging()

    from blueprints.admin import admin_bp, db, login_manager, csrf
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    app.register_blueprint(admin_bp)

    @app.errorhandler(400)
    @app.errorhandler(CSRFError)
    def bad_request(e):
        return render_template("errors/400.html"), 400

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(e):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    return app


if __name__ == "__main__":
    # HOST=0.0.0.0 включает START.bat, чтобы сайт открывался и с телефона по Wi-Fi.
    host = os.getenv("HOST", "127.0.0.1")
    create_app().run(host=host, port=5000, debug=(host == "127.0.0.1"))
