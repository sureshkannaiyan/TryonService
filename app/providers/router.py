"""Provider selection and conservative automatic failover."""
from app.providers.base import ProviderCallError
from app.providers.factory import build_provider


async def submit_with_failover(
    configuration, *, person_image: bytes, garment_images: list[bytes], profile: str
):
    """Submit to primary; fail over only after a definitive retryable rejection.

    A timeout or 5xx after submission is ambiguous and never triggers fallback:
    the primary may already have accepted or completed the generation.
    """
    primary = build_provider(configuration.primary_provider, configuration)
    try:
        submission = await primary.submit(
            person_image=person_image, garment_images=garment_images, profile=profile
        )
        return configuration.primary_provider, submission
    except ProviderCallError as exc:
        if (
            not configuration.automatic_failover
            or not configuration.fallback_provider
            or exc.accepted is not False
            or not exc.retryable
        ):
            raise
    fallback = build_provider(configuration.fallback_provider, configuration)
    submission = await fallback.submit(
        person_image=person_image, garment_images=garment_images, profile=profile
    )
    return configuration.fallback_provider, submission
