from types import SimpleNamespace

import pytest

from app.providers.base import ProviderCallError, ProviderSubmission
from app.providers import router as provider_router


class _PrimaryUnavailable:
    async def submit(self, **kwargs):
        raise ProviderCallError("PROVIDER_TEMPORARILY_UNAVAILABLE", accepted=False, retryable=True)


class _AmbiguousPrimary:
    async def submit(self, **kwargs):
        raise ProviderCallError("PROVIDER_SUBMISSION_UNKNOWN", accepted=None)


class _Fallback:
    async def submit(self, **kwargs):
        return ProviderSubmission(private_reference="fallback:job-123")


@pytest.mark.asyncio
async def test_definitive_retryable_rejection_uses_fallback(monkeypatch):
    config = SimpleNamespace(
        primary_provider="pruna",
        fallback_provider="openai_image",
        automatic_failover=True,
    )
    monkeypatch.setattr(
        provider_router, "build_provider",
        lambda code, _: _PrimaryUnavailable() if code == "pruna" else _Fallback(),
    )
    provider, submission = await provider_router.submit_with_failover(
        config, person_image=b"person", garment_images=[b"garment"], profile="apparel.standard"
    )
    assert provider == "openai_image"
    assert submission.private_reference == "fallback:job-123"


@pytest.mark.asyncio
async def test_ambiguous_submission_never_uses_fallback(monkeypatch):
    config = SimpleNamespace(
        primary_provider="pruna",
        fallback_provider="openai_image",
        automatic_failover=True,
    )
    calls = []
    def build(code, _):
        calls.append(code)
        return _AmbiguousPrimary() if code == "pruna" else _Fallback()
    monkeypatch.setattr(provider_router, "build_provider", build)
    with pytest.raises(ProviderCallError) as exc:
        await provider_router.submit_with_failover(
            config, person_image=b"person", garment_images=[b"garment"], profile="apparel.standard"
        )
    assert exc.value.accepted is None
    assert calls == ["pruna"]


@pytest.mark.asyncio
async def test_disabled_failover_does_not_use_fallback(monkeypatch):
    config = SimpleNamespace(
        primary_provider="pruna",
        fallback_provider="openai_image",
        automatic_failover=False,
    )
    calls = []
    def build(code, _):
        calls.append(code)
        return _PrimaryUnavailable() if code == "pruna" else _Fallback()
    monkeypatch.setattr(provider_router, "build_provider", build)
    with pytest.raises(ProviderCallError):
        await provider_router.submit_with_failover(
            config, person_image=b"person", garment_images=[b"garment"], profile="apparel.standard"
        )
    assert calls == ["pruna"]


@pytest.mark.asyncio
async def test_poll_existing_job_uses_disabled_original_provider(monkeypatch):
    from app.services import provider_execution

    config = SimpleNamespace(
        pruna_enabled=False,
        pruna_credential_encrypted="encrypted",
        pruna_model_profile="p-image-try-on",
    )
    class _ExistingProvider:
        async def poll(self, *, private_reference):
            return private_reference

    monkeypatch.setattr(provider_execution, "build_provider",
                        lambda code, configuration, **kwargs: (
                            _ExistingProvider() if kwargs.get("require_enabled") is False
                            else (_ for _ in ()).throw(AssertionError("poll must bypass new-job enablement"))
                        ))
    result = await provider_execution.poll_existing_tryon(
        config, provider_code="pruna", private_reference="pruna:accepted-job"
    )
    assert result == "pruna:accepted-job"
