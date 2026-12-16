"""Provider configuration and selection. Provider secrets are encrypted at rest."""
from __future__ import annotations

import enum
from dataclasses import dataclass

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import ProviderConfiguration


class ProviderCode(str, enum.Enum):
    openai_image = "openai_image"
    pruna = "pruna"


@dataclass(frozen=True)
class ProviderSelection:
    primary: ProviderCode
    fallback: ProviderCode | None
    automatic_failover: bool


def _cipher() -> Fernet:
    key = get_settings().provider_encryption_key
    if not key:
        raise RuntimeError("PROVIDER_ENCRYPTION_KEY is not configured")
    return Fernet(key.encode())


def encrypt_secret(value: str) -> str:
    return _cipher().encrypt(value.encode()).decode()


def decrypt_secret(value: str) -> str:
    try:
        return _cipher().decrypt(value.encode()).decode()
    except InvalidToken as exc:
        raise RuntimeError("Provider credential cannot be decrypted") from exc


async def get_active_configuration(session: AsyncSession) -> ProviderConfiguration:
    result = await session.execute(
        select(ProviderConfiguration).where(ProviderConfiguration.configuration_key == "global")
    )
    config = result.scalar_one_or_none()
    if config is None:
        raise RuntimeError("Provider configuration has not been initialized by Super Admin")
    if not config.enabled:
        raise RuntimeError("Virtual try-on processing is administratively disabled")
    return config


async def select_provider(session: AsyncSession) -> ProviderSelection:
    config = await get_active_configuration(session)
    return ProviderSelection(
        primary=ProviderCode(config.primary_provider),
        fallback=ProviderCode(config.fallback_provider) if config.fallback_provider else None,
        automatic_failover=config.automatic_failover,
    )
