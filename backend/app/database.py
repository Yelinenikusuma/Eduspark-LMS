
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings


# Check database type
is_sqlite = settings.DATABASE_URL.startswith("sqlite")

# Database engine configuration
engine_kwargs = {
    "pool_pre_ping": True,
}

if is_sqlite:
    engine_kwargs["connect_args"] = {
        "check_same_thread": False
    }
else:
    # TiDB Cloud TLS certificate
    ca_file = (
        Path(__file__).resolve().parent.parent
        / "certs"
        / "isrgrootx1.pem"
    )

    if not ca_file.exists():
        raise FileNotFoundError(
            f"TiDB CA certificate not found: {ca_file}"
        )

    engine_kwargs["connect_args"] = {
        "ssl": {
            "ca": str(ca_file)
        }
    }

    engine_kwargs["pool_recycle"] = 1800
    engine_kwargs["pool_size"] = 10
    engine_kwargs["max_overflow"] = 20


# Create database engine
engine = create_engine(
    settings.DATABASE_URL,
    **engine_kwargs
)


# Enable foreign keys for SQLite
if is_sqlite:

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


# Database session
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


# SQLAlchemy base model
Base = declarative_base()


# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
