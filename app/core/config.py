from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Menmozhi TryOn"
    environment: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/v1"
    secret_key: str
    database_url: str
    redis_url: str = "redis://localhost:6379/0"
    free_trial_generations: int = 3
    subscription_gst_bps: int = 1800
    yearly_discount_bps: int = 500
    payg_min_topup_paise: int = 9900
    provider_encryption_key: str = ""
    platform_admin_api_token: str = ""

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
