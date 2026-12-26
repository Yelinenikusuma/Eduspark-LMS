import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "EduSpark")
    APP_ENV: str = os.getenv("APP_ENV", "development")
    TAGLINE: str = "Learn. Grow. Shine."
    SECRET_KEY: str = os.getenv(
        "SECRET_KEY", "eduspark-dev-secret-change-in-production-2026-x9k2m"
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "720")
    )

    # Defaults to SQLite local dev file ONLY if DATABASE_URL is not set;
    # set DATABASE_URL=mysql+mysqldb://... in backend/.env for MySQL 8.0.
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'eduspark_dev.db').as_posix()}",
    )

    CORS_ORIGINS: list[str] = [
        o.strip()
        for o in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
        ).split(",")
        if o.strip()
    ]

    ADMIN_FULL_NAME: str = os.getenv("ADMIN_FULL_NAME", "Kusuma")
    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL", "kusuma@eduspark.edu")
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "Kusuma@2026")
    ADMIN_PHONE: str = os.getenv("ADMIN_PHONE", "+91-9000000001")

    STORAGE_BACKEND: str = os.getenv("STORAGE_BACKEND", "local").lower()
    UPLOAD_DIR: Path = BASE_DIR / os.getenv("UPLOAD_DIR", "uploads")
    MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "25"))

    CLOUDINARY_CLOUD_NAME: str = os.getenv("CLOUDINARY_CLOUD_NAME", "")
    CLOUDINARY_API_KEY: str = os.getenv("CLOUDINARY_API_KEY", "")
    CLOUDINARY_API_SECRET: str = os.getenv("CLOUDINARY_API_SECRET", "")

    AWS_ACCESS_KEY_ID: str = os.getenv("AWS_ACCESS_KEY_ID", "")
    AWS_SECRET_ACCESS_KEY: str = os.getenv("AWS_SECRET_ACCESS_KEY", "")
    AWS_REGION: str = os.getenv("AWS_REGION", "ap-south-1")
    AWS_S3_BUCKET: str = os.getenv("AWS_S3_BUCKET", "")

    SEED_DEMO_DATA: bool = os.getenv("SEED_DEMO_DATA", "true").lower() in (
        "1",
        "true",
        "yes",
    )

    # Path to the official logo asset (when present)
    LOGO_PATH: Path = (
        BASE_DIR.parent / "frontend" / "public" / "eduspark-logo.png"
    )


settings = Settings()
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
