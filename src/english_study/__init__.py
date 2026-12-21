"""English Study: flashcard + quiz web app (Flask + SQLite or MySQL)."""

from flask import Flask

from .config import default_database_uri
from .models import db


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY="dev-local-only",
        SQLALCHEMY_DATABASE_URI=default_database_uri(),
        # MySQL closes idle connections; check each one before reusing it.
        SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping": True},
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    from .manage import bp as manage_bp
    from .routes import bp

    app.register_blueprint(bp)
    app.register_blueprint(manage_bp)

    with app.app_context():
        db.create_all()
        if not app.config.get("TESTING"):
            from .seed import seed_sample_deck_once

            seed_sample_deck_once()

    return app
