from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    """
    Base class for all SQLAlchemy 2.0 models.
    All models must inherit from this class to be registered
    with the shared metadata for Alembic migrations.
    """
    pass

# Model imports removed to prevent circular dependencies at startup.
# Models are imported explicitly in alembic/env.py.
