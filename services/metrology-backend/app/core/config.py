from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "CALIBRATION SYSTEM — AIQ & Metrology Platform"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "production"

    GAUGE_DATABASE_URL: str = "sqlite+aiosqlite:///./calib_gauge_dev.db"
    METRO_DATABASE_URL: str = "sqlite+aiosqlite:///./calib_metro_dev.db"

    REDIS_URL: str = "redis://localhost:6379/0"

    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "sbdma_worm_admin"
    MINIO_SECRET_KEY: str = "ChangeMe_MinioWormSecret_2026!"
    MINIO_SECURE: bool = False
    MINIO_BUCKET_RAW: str = "aiq-raw-evidence"
    MINIO_BUCKET_CERTS: str = "aiq-signed-certificates"

    KEYCLOAK_ISSUER: str = "http://localhost/auth/realms/calibration-lab"
    OPENCHROM_URL: str = "http://localhost:8085"
    DOCUMENSO_URL: str = "http://localhost/sign"
    DOCUMENSO_API_KEY: str = "dev-api-key"

    AUDIT_HMAC_SECRET: str = "dev-hmac-secret-key"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
