import pytest
from pydantic import ValidationError

from app.schemas.providers import ProviderConfigurationUpdate


def test_pruna_primary_with_openai_fallback_is_valid() -> None:
    config = ProviderConfigurationUpdate(
        primary_provider="pruna", fallback_provider="openai_image",
        pruna_enabled=True, openai_enabled=True,
    )
    assert config.primary_provider == "pruna"
    assert config.fallback_provider == "openai_image"
    assert config.automatic_failover is True


def test_same_provider_cannot_be_primary_and_fallback() -> None:
    with pytest.raises(ValidationError):
        ProviderConfigurationUpdate(
            primary_provider="pruna", fallback_provider="pruna", pruna_enabled=True,
        )


def test_disabled_provider_cannot_be_selected() -> None:
    with pytest.raises(ValidationError):
        ProviderConfigurationUpdate(
            primary_provider="openai_image", openai_enabled=False, pruna_enabled=True,
        )
