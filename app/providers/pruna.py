"""Pruna P-Image-Try-On adapter using the documented asynchronous API."""
from __future__ import annotations

from urllib.parse import urlparse

import httpx

from app.providers.base import ProviderCallError, ProviderHealth, ProviderResult, ProviderSubmission, TryOnProvider

API_ROOT = "https://api.pruna.ai/v1"
_HEALTH_PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000b49444154789c63606060f80f00010501012718e3660000000049454e44ae426082"
)


class PrunaTryOnProvider(TryOnProvider):
    def __init__(self, api_key: str, model_profile: str = "p-image-try-on"):
        self.api_key = api_key
        self.model_profile = model_profile
        self.timeout = httpx.Timeout(180.0, connect=15.0)

    @property
    def headers(self) -> dict[str, str]:
        return {"apikey": self.api_key}

    @staticmethod
    def _mime(data: bytes) -> tuple[str, str]:
        if data.startswith(bytes.fromhex("89504e470d0a1a0a")):
            return "image.png", "image/png"
        if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
            return "image.webp", "image/webp"
        return "image.jpg", "image/jpeg"

    async def _upload(self, client: httpx.AsyncClient, data: bytes) -> str:
        filename, mime = self._mime(data)
        try:
            response = await client.post(
                f"{API_ROOT}/files",
                headers=self.headers,
                files={"content": (filename, data, mime)},
            )
        except httpx.TimeoutException as exc:
            raise ProviderCallError("PROVIDER_UPLOAD_TIMEOUT", accepted=False, retryable=True) from exc
        except httpx.HTTPError as exc:
            raise ProviderCallError("PROVIDER_CONNECTION_ERROR", accepted=False, retryable=True) from exc
        if response.status_code >= 500 or response.status_code == 429:
            raise ProviderCallError("PROVIDER_TEMPORARILY_UNAVAILABLE", accepted=False, retryable=True)
        if response.is_error:
            raise ProviderCallError("PROVIDER_INPUT_REJECTED", accepted=False)
        try:
            payload = response.json()
            file_id = payload.get("id")
            get_url = (payload.get("urls") or {}).get("get")
            if get_url:
                parsed = urlparse(get_url)
                if parsed.scheme == "https" and parsed.netloc == "api.pruna.ai" and parsed.path.startswith("/v1/files/"):
                    return get_url
                raise ValueError("Unexpected file URL")
            if file_id and str(file_id).startswith("file-"):
                return f"{API_ROOT}/files/{file_id}"
        except (ValueError, TypeError):
            pass
        raise ProviderCallError("PROVIDER_INVALID_RESPONSE", accepted=False)

    async def submit(self, *, person_image: bytes, garment_images: list[bytes], profile: str) -> ProviderSubmission:
        if not garment_images or len(garment_images) > 11:
            raise ProviderCallError("INVALID_GARMENT_COUNT", accepted=False)
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            person_url = await self._upload(client, person_image)
            garment_urls = [await self._upload(client, image) for image in garment_images]
            body = {
                "input": {
                    "person_image": person_url,
                    "garment_images": garment_urls,
                    "preserve_input_size": True,
                    "output_format": "jpg",
                    "output_quality": 95,
                }
            }
            try:
                response = await client.post(
                    f"{API_ROOT}/predictions",
                    headers={**self.headers, "Model": self.model_profile, "Content-Type": "application/json"},
                    json=body,
                )
            except (httpx.ConnectTimeout, httpx.ConnectError) as exc:
                raise ProviderCallError("PROVIDER_CONNECTION_ERROR", accepted=False, retryable=True) from exc
            except (httpx.TimeoutException, httpx.HTTPError) as exc:
                raise ProviderCallError("PROVIDER_SUBMISSION_UNKNOWN", accepted=None) from exc
            if response.status_code == 429:
                raise ProviderCallError("PROVIDER_TEMPORARILY_UNAVAILABLE", accepted=False, retryable=True)
            if response.status_code == 503 or response.status_code >= 500:
                raise ProviderCallError("PROVIDER_SUBMISSION_UNKNOWN", accepted=None)
            if 400 <= response.status_code < 500:
                raise ProviderCallError("PROVIDER_INPUT_REJECTED", accepted=False)
            if response.status_code >= 500:
                raise ProviderCallError("PROVIDER_SUBMISSION_UNKNOWN", accepted=None)
            try:
                payload = response.json()
                prediction_id = payload.get("id")
                if prediction_id:
                    return ProviderSubmission(private_reference=f"pruna:{prediction_id}")
                generation_url = payload.get("generation_url")
                if payload.get("status") == "succeeded" and generation_url:
                    return ProviderSubmission(private_reference=f"pruna-url:{generation_url}")
            except (ValueError, TypeError):
                pass
            raise ProviderCallError("PROVIDER_SUBMISSION_UNKNOWN", accepted=None)

    async def poll(self, *, private_reference: str) -> ProviderResult:
        if private_reference.startswith("pruna-url:"):
            return await self._download(private_reference.removeprefix("pruna-url:"))
        if not private_reference.startswith("pruna:"):
            raise ProviderCallError("INVALID_PRIVATE_PROVIDER_REFERENCE", accepted=True)
        prediction_id = private_reference.removeprefix("pruna:")
        if not prediction_id or "/" in prediction_id or ".." in prediction_id:
            raise ProviderCallError("INVALID_PRIVATE_PROVIDER_REFERENCE", accepted=True)
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(
                    f"{API_ROOT}/predictions/status/{prediction_id}", headers=self.headers
                )
                response.raise_for_status()
                payload = response.json()
            except httpx.HTTPError as exc:
                raise ProviderCallError("PROVIDER_STATUS_UNAVAILABLE", accepted=True, retryable=True) from exc
            except ValueError as exc:
                raise ProviderCallError("PROVIDER_INVALID_RESPONSE", accepted=True) from exc
            status = str(payload.get("status", "")).lower()
            if status in {"starting", "processing", "queued", "pending"}:
                return ProviderResult(state="processing")
            if status == "succeeded":
                url = payload.get("generation_url")
                if not url:
                    return ProviderResult(state="failed", safe_failure_code="PROVIDER_RESULT_MISSING")
                return await self._download(url, client=client)
            if status in {"failed", "canceled", "cancelled"}:
                return ProviderResult(state="failed", safe_failure_code="PROVIDER_GENERATION_FAILED")
            return ProviderResult(state="processing")

    async def _download(self, url: str, *, client: httpx.AsyncClient | None = None) -> ProviderResult:
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.netloc != "api.pruna.ai" or not parsed.path.startswith("/v1/predictions/delivery/"):
            raise ProviderCallError("PROVIDER_INVALID_RESULT_URL", accepted=True)
        owns_client = client is None
        session = client or httpx.AsyncClient(timeout=self.timeout)
        try:
            response = await session.get(url, headers=self.headers)
            response.raise_for_status()
            if not response.content:
                return ProviderResult(state="failed", safe_failure_code="PROVIDER_EMPTY_RESULT")
            return ProviderResult(state="succeeded", result_bytes=response.content)
        except httpx.HTTPError as exc:
            raise ProviderCallError("PROVIDER_RESULT_DOWNLOAD_FAILED", accepted=True, retryable=True) from exc
        finally:
            if owns_client:
                await session.aclose()

    async def health_check(self) -> ProviderHealth:
        # Synthetic image upload validates the credential without generating an image.
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                await self._upload(client, _HEALTH_PNG)
                return ProviderHealth(True, "healthy", "API key accepted; upload endpoint reachable.")
            except ProviderCallError as exc:
                return ProviderHealth(False, "unavailable", exc.safe_code)
