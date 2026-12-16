"""Construct adapters from encrypted global provider configuration."""
from app.providers.configuration import decrypt_secret
from app.providers.openai_image import OpenAIImageEditProvider
from app.providers.pruna import PrunaTryOnProvider


def build_provider(provider_code: str, configuration, *, require_enabled: bool = True):
    """Build an adapter.

    New submissions require the provider to be enabled. Existing jobs may still
    poll their originally selected provider after Super Admin disables it for
    new traffic, so polling callers can explicitly bypass that routing flag.
    """
    if provider_code == "pruna":
        if require_enabled and not configuration.pruna_enabled:
            raise RuntimeError("Pruna provider is disabled for new submissions")
        if not configuration.pruna_credential_encrypted:
            raise RuntimeError("Pruna provider credentials are not configured")
        return PrunaTryOnProvider(
            decrypt_secret(configuration.pruna_credential_encrypted),
            configuration.pruna_model_profile,
        )
    if provider_code == "openai_image":
        if require_enabled and not configuration.openai_enabled:
            raise RuntimeError("OpenAI image provider is disabled for new submissions")
        if not configuration.openai_credential_encrypted:
            raise RuntimeError("OpenAI image provider credentials are not configured")
        return OpenAIImageEditProvider(
            decrypt_secret(configuration.openai_credential_encrypted),
            configuration.openai_model,
        )
    raise ValueError("Unsupported provider")
