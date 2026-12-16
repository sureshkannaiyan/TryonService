"""Execution helpers shared by the async worker and playground/API services."""
from app.providers.configuration import get_active_configuration
from app.providers.factory import build_provider
from app.providers.router import submit_with_failover


async def submit_configured_tryon(session, *, person_image: bytes, garment_images: list[bytes], profile: str):
    """Resolve current global routing, submit, and return private provider metadata.

    The caller must persist provider_code and private_reference on TryOnJob in the
    same durable workflow before acknowledging the queued job to the caller.
    """
    configuration = await get_active_configuration(session)
    return await submit_with_failover(
        configuration,
        person_image=person_image,
        garment_images=garment_images,
        profile=profile,
    )


async def poll_existing_tryon(configuration, *, provider_code: str, private_reference: str):
    """Poll with the same provider that accepted the original job.

    Provider disablement controls new submissions only; it must not strand jobs
    that were already accepted by that provider.
    """
    provider = build_provider(provider_code, configuration, require_enabled=False)
    return await provider.poll(private_reference=private_reference)
