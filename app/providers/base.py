"""Provider-neutral interface. Implementations and credentials remain private."""
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class ProviderSubmission:
    private_reference: str


@dataclass(frozen=True)
class ProviderResult:
    state: str
    result_bytes: bytes | None = None
    safe_failure_code: str | None = None


class TryOnProvider(ABC):
    @abstractmethod
    async def submit(self, *, person_image: bytes, garment_images: list[bytes], profile: str) -> ProviderSubmission:
        raise NotImplementedError

    @abstractmethod
    async def poll(self, *, private_reference: str) -> ProviderResult:
        raise NotImplementedError
