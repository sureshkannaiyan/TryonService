"""Provider-neutral contract. Upstream identifiers and diagnostics remain private."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class ProviderResult:
    state: str
    result_bytes: bytes | None = None
    safe_failure_code: str | None = None


@dataclass(frozen=True)
class ProviderSubmission:
    # Opaque, provider-private reference. Never serialize to tenant-facing responses.
    private_reference: str | None = None
    # Synchronous providers can return their completed output immediately.
    immediate_result: ProviderResult | None = None


@dataclass(frozen=True)
class ProviderHealth:
    healthy: bool
    status: str
    message: str


class ProviderCallError(RuntimeError):
    """Sanitized provider failure with explicit submission-acceptance semantics."""

    def __init__(self, safe_code: str, *, accepted: bool | None, retryable: bool = False):
        super().__init__(safe_code)
        self.safe_code = safe_code
        self.accepted = accepted
        self.retryable = retryable


class TryOnProvider(ABC):
    @abstractmethod
    async def submit(
        self, *, person_image: bytes, garment_images: list[bytes], profile: str
    ) -> ProviderSubmission:
        raise NotImplementedError

    @abstractmethod
    async def poll(self, *, private_reference: str) -> ProviderResult:
        raise NotImplementedError

    @abstractmethod
    async def health_check(self) -> ProviderHealth:
        raise NotImplementedError
