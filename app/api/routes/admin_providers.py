"""Super Admin-only provider settings and diagnostics API.

The bootstrap token is temporary until OTP/session-based platform-admin RBAC is
implemented. Never place this token in browser code.
"""
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import AuditLog, ProviderConfiguration
from app.db.session import get_db
from app.providers.configuration import encrypt_secret
from app.providers.factory import build_provider
from app.schemas.providers import (
    ProviderConfigurationResponse,
    ProviderConfigurationUpdate,
    ProviderHealthResponse,
)

router = APIRouter(prefix="/admin/providers", tags=["platform-admin"])


async def require_platform_admin(
    x_platform_admin_token: str | None = Header(default=None, alias="X-Platform-Admin-Token"),
) -> None:
    expected = get_settings().platform_admin_api_token
    if not expected or not x_platform_admin_token or not secrets.compare_digest(
        expected, x_platform_admin_token
    ):
        raise HTTPException(status_code=403, detail={"code": "PLATFORM_ADMIN_REQUIRED"})


def to_response(row: ProviderConfiguration) -> ProviderConfigurationResponse:
    return ProviderConfigurationResponse(
        primary_provider=row.primary_provider,
        fallback_provider=row.fallback_provider,
        automatic_failover=row.automatic_failover,
        enabled=row.enabled,
        openai_model=row.openai_model,
        pruna_model_profile=row.pruna_model_profile,
        openai_enabled=row.openai_enabled,
        pruna_enabled=row.pruna_enabled,
        openai_credential_configured=bool(row.openai_credential_encrypted),
        pruna_credential_configured=bool(row.pruna_credential_encrypted),
        last_health_check_at=row.last_health_check_at,
        last_health_status=row.last_health_status,
        last_health_message=row.last_health_message,
    )


@router.get("", response_model=ProviderConfigurationResponse,
            dependencies=[Depends(require_platform_admin)])
async def get_provider_settings(db: AsyncSession = Depends(get_db)):
    row = (await db.execute(select(ProviderConfiguration).where(
        ProviderConfiguration.configuration_key == "global"
    ))).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "PROVIDER_CONFIGURATION_NOT_INITIALIZED"})
    return to_response(row)


@router.put("", response_model=ProviderConfigurationResponse,
            dependencies=[Depends(require_platform_admin)])
async def update_provider_settings(
    payload: ProviderConfigurationUpdate,
    db: AsyncSession = Depends(get_db),
):
    row = (await db.execute(select(ProviderConfiguration).where(
        ProviderConfiguration.configuration_key == "global"
    ).with_for_update())).scalar_one_or_none()
    if row is None:
        row = ProviderConfiguration(configuration_key="global")
        db.add(row)

    credentials = {
        "openai_image": payload.openai_api_key or row.openai_credential_encrypted,
        "pruna": payload.pruna_api_key or row.pruna_credential_encrypted,
    }
    for selected in (payload.primary_provider, payload.fallback_provider):
        if selected and not credentials[selected]:
            raise HTTPException(status_code=422, detail={"code": "PROVIDER_CREDENTIAL_REQUIRED"})

    row.primary_provider = payload.primary_provider
    row.fallback_provider = payload.fallback_provider
    row.automatic_failover = payload.automatic_failover
    row.enabled = payload.enabled
    row.openai_model = payload.openai_model
    row.pruna_model_profile = payload.pruna_model_profile
    row.openai_enabled = payload.openai_enabled
    row.pruna_enabled = payload.pruna_enabled
    if payload.openai_api_key:
        row.openai_credential_encrypted = encrypt_secret(payload.openai_api_key)
    if payload.pruna_api_key:
        row.pruna_credential_encrypted = encrypt_secret(payload.pruna_api_key)
    row.last_health_status = "not_checked"
    row.last_health_message = "Configuration changed; run provider connectivity test."
    row.last_health_check_at = None

    await db.flush()
    db.add(AuditLog(
        tenant_id=None,
        actor_user_id=None,
        action="provider.configuration.updated",
        target_type="provider_configuration",
        target_id=row.id,
        details={
            "primary_provider": row.primary_provider,
            "fallback_provider": row.fallback_provider,
            "automatic_failover": row.automatic_failover,
            "enabled": row.enabled,
        },
    ))
    await db.commit()
    await db.refresh(row)
    return to_response(row)


@router.post("/test", response_model=ProviderHealthResponse,
             dependencies=[Depends(require_platform_admin)])
async def test_provider_connectivity(
    provider_code: str,
    db: AsyncSession = Depends(get_db),
):
    if provider_code not in {"openai_image", "pruna"}:
        raise HTTPException(status_code=422, detail={"code": "UNSUPPORTED_PROVIDER"})
    row = (await db.execute(select(ProviderConfiguration).where(
        ProviderConfiguration.configuration_key == "global"
    ).with_for_update())).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "PROVIDER_CONFIGURATION_NOT_INITIALIZED"})
    try:
        provider = build_provider(provider_code, row)
        health = await provider.health_check()
    except (RuntimeError, ValueError):
        health = None
    if health is None:
        healthy, status, message = False, "not_configured", "Provider credentials or encryption are not configured."
    else:
        healthy, status, message = health.healthy, health.status, health.message
    row.last_health_check_at = datetime.now(timezone.utc)
    row.last_health_status = status
    row.last_health_message = message[:240]
    db.add(AuditLog(
        tenant_id=None,
        actor_user_id=None,
        action="provider.connectivity_tested",
        target_type="provider_configuration",
        target_id=row.id,
        details={"provider": provider_code, "status": status},
    ))
    await db.commit()
    return ProviderHealthResponse(provider=provider_code, healthy=healthy, status=status, message=message)
