
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "EduSpark")
    APP_ENV: str = os.getenv("APP_ENV", "development").lower()
    TAGLINE: str = "Learn. Grow. Shine."

    # Security
    _secret_key: str = os.getenv("SECRET_KEY", "")
    if APP_ENV == "production" and not _secret_key:
        raise RuntimeError("SECRET_KEY must be configured in production.")

    SECRET_KEY: str = _secret_key or "local-development-only-secret"
    ALGORITHM: str = "HS256"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "720")
    )

    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'eduspark_dev.db').as_posix()}",
    )

    # CORS
    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
        ).split(",")
        if origin.strip()
    ]

    # Super Admin credentials: configure through environment variables
    ADMIN_FULL_NAME: str = os.getenv("ADMIN_FULL_NAME", "")
    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL", "")
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "")
    ADMIN_PHONE: str = os.getenv("ADMIN_PHONE", "")

    # File storage
    STORAGE_BACKEND: str = os.getenv("STORAGE_BACKEND", "local").lower()
    UPLOAD_DIR: Path = BASE_DIR / os.getenv("UPLOAD_DIR", "uploads")
    MAX_UPLOAD_SIZE_MB: int = int(
        os.getenv("MAX_UPLOAD_SIZE_MB", "25")
    )

    # Cloudinary
    CLOUDINARY_CLOUD_NAME: str = os.getenv("CLOUDINARY_CLOUD_NAME", "")
    CLOUDINARY_API_KEY: str = os.getenv("CLOUDINARY_API_KEY", "")
    CLOUDINARY_API_SECRET: str = os.getenv("CLOUDINARY_API_SECRET", "")

    # AWS S3
    AWS_ACCESS_KEY_ID: str = os.getenv("AWS_ACCESS_KEY_ID", "")
    AWS_SECRET_ACCESS_KEY: str = os.getenv("AWS_SECRET_ACCESS_KEY", "")
    AWS_REGION: str = os.getenv("AWS_REGION", "ap-south-1")
    AWS_S3_BUCKET: str = os.getenv("AWS_S3_BUCKET", "")

    # Demo data is enabled locally, disabled by default in production
    SEED_DEMO_DATA: bool = os.getenv(
        "SEED_DEMO_DATA",
        "false" if APP_ENV == "production" else "true",
    ).lower() in ("1", "true", "yes")

    # Official logo
    LOGO_PATH: Path = (
        BASE_DIR.parent / "frontend" / "public" / "eduspark-logo.png"
    )


settings = Settings()

settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
