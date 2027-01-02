"""Extension objects live here, created without an app.

The same three steps for every extension: a module-level object here,
init_app(app) in the factory, settings from the config class.
"""

from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()