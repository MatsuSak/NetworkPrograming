from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    postgres_user: str = "sensor"
    postgres_password: str = "sensor_pass"
    postgres_db: str = "sensor_data"
    postgres_host: str = "postgres"
    postgres_port: int = 5432

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    model_config = {"env_file": ".env"}


settings = Settings()
