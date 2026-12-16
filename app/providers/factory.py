"""Construct adapters from encrypted global provider configuration."""
from app.providers.configuration import decrypt_secret
from app.providers.openai_image import OpenAIImageEditProvider
from app.providers.pruna import PrunaTryOnProvider


def build_provider(provider_code: str, configuration):
    if provider_code == "pruna":
        if not configuration.pruna_enabled or not configuration.pruna_credential_encrypted:
            raise RuntimeError("Pruna provider is not configured and enabled")
        return PrunaTryOnProvider(
            decrypt_secret(configuration.pruna_credential_encrypted),
            configuration.pruna_model_profile,
        )
    if provider_code == "openai_image":
        if not configuration.openai_enabled or not configuration.openai_credential_encrypted:
            raise RuntimeError("OpenAI image provider is not configured and enabled")
        return OpenAIImageEditProvider(
            decrypt_secret(configuration.openai_credential_encrypted),
            configuration.openai_model,
        )
    raise ValueError("Unsupported provider")
