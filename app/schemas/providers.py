from datetime import datetime
from pydantic import BaseModel, Field, model_validator


class ProviderConfigurationUpdate(BaseModel):
    primary_provider: str = Field(pattern="^(openai_image|pruna)$")
    fallback_provider: str | None = Field(default=None, pattern="^(openai_image|pruna)$")
    automatic_failover: bool = True
    enabled: bool = True
    openai_model: str = Field(default="gpt-image-2.6-sunburst", min_length=2, max_length=120)
    pruna_model_profile: str = Field(default="p-image-try-on", min_length=2, max_length=120)
    openai_api_key: str | None = Field(default=None, min_length=8)
    pruna_api_key: str | None = Field(default=None, min_length=8)
    openai_enabled: bool = False
    pruna_enabled: bool = True

    @model_validator(mode="after")
    def validate_routes(self):
        if self.fallback_provider == self.primary_provider:
            raise ValueError("Fallback provider must differ from primary provider")
        if self.primary_provider == "openai_image" and not self.openai_enabled:
            raise ValueError("Primary image provider must be enabled")
        if self.primary_provider == "pruna" and not self.pruna_enabled:
            raise ValueError("Primary Pruna provider must be enabled")
        if self.fallback_provider == "openai_image" and not self.openai_enabled:
            raise ValueError("Fallback image provider must be enabled")
        if self.fallback_provider == "pruna" and not self.pruna_enabled:
            raise ValueError("Fallback Pruna provider must be enabled")
        return self


class ProviderConfigurationResponse(BaseModel):
    primary_provider: str
    fallback_provider: str | None
    automatic_failover: bool
    enabled: bool
    openai_model: str
    pruna_model_profile: str
    openai_enabled: bool
    pruna_enabled: bool
    openai_credential_configured: bool
    pruna_credential_configured: bool
    last_health_check_at: datetime | None
    last_health_status: str | None
    last_health_message: str | None


class ProviderHealthResponse(BaseModel):
    provider: str
    healthy: bool
    status: str
    message: str
