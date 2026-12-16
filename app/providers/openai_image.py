"""OpenAI GPT Image edit adapter; experimental for virtual try-on fidelity."""
from __future__ import annotations

import base64

import httpx

from app.providers.base import ProviderCallError, ProviderHealth, ProviderResult, ProviderSubmission, TryOnProvider

API_ROOT = "https://api.openai.com/v1"


class OpenAIImageEditProvider(TryOnProvider):
    def __init__(self, api_key: str, model: str = "gpt-image-2.6-sunburst"):
        self.api_key = api_key
        self.model = model
        self.timeout = httpx.Timeout(240.0, connect=20.0)

    @staticmethod
    def _mime(data: bytes) -> tuple[str, str]:
        if data.startswith(bytes.fromhex("89504e470d0a1a0a")):
            return "input.png", "image/png"
        if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
            return "input.webp", "image/webp"
        return "input.jpg", "image/jpeg"

    async def submit(self, *, person_image: bytes, garment_images: list[bytes], profile: str) -> ProviderSubmission:
        if not garment_images or len(garment_images) > 11:
            raise ProviderCallError("INVALID_GARMENT_COUNT", accepted=False)
        prompt = (
            "Perform a photorealistic virtual garment try-on edit. The FIRST input image is the "
            "person and must remain the base image. The remaining images are garment product "
            "references. Dress the same person in the referenced garment(s), preserving the "
            "person's identity, face, body proportions, pose, hands, camera framing and original "
            "background. Reproduce garment colors, patterns, fabric texture, cut and details as "
            "faithfully as possible. Do not create a collage, extra people, text, labels or a new "
            "background. Make a natural, realistic fit. If multiple garments are supplied, combine "
            "them as a coherent outfit. Internal profile context: " + profile[:80]
        )
        images = [person_image, *garment_images]
        multipart = []
        for data in images:
            filename, mime = self._mime(data)
            multipart.append(("image[]", (filename, data, mime)))
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{API_ROOT}/images/edits",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    data={
                        "model": self.model,
                        "prompt": prompt,
                        "quality": "high",
                        "output_format": "png",
                        "n": "1",
                    },
                    files=multipart,
                )
        except (httpx.ConnectTimeout, httpx.ConnectError) as exc:
            raise ProviderCallError("PROVIDER_CONNECTION_ERROR", accepted=False, retryable=True) from exc
        except (httpx.TimeoutException, httpx.HTTPError) as exc:
            # Synchronous edit may have completed upstream; do not retry via fallback.
            raise ProviderCallError("PROVIDER_SUBMISSION_UNKNOWN", accepted=None) from exc
        if response.status_code == 429:
            raise ProviderCallError("PROVIDER_TEMPORARILY_UNAVAILABLE", accepted=False, retryable=True)
        if response.status_code == 503 or response.status_code >= 500:
            raise ProviderCallError("PROVIDER_SUBMISSION_UNKNOWN", accepted=None)
        if 400 <= response.status_code < 500:
            raise ProviderCallError("PROVIDER_REQUEST_REJECTED", accepted=False)
        if response.status_code >= 500:
            raise ProviderCallError("PROVIDER_SUBMISSION_UNKNOWN", accepted=None)
        try:
            payload = response.json()
            encoded = payload["data"][0]["b64_json"]
            image_bytes = base64.b64decode(encoded, validate=True)
            if not image_bytes:
                raise ValueError("empty output")
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ProviderCallError("PROVIDER_INVALID_RESPONSE", accepted=None) from exc
        return ProviderSubmission(
            immediate_result=ProviderResult(state="succeeded", result_bytes=image_bytes)
        )

    async def poll(self, *, private_reference: str) -> ProviderResult:
        raise ProviderCallError("SYNCHRONOUS_PROVIDER_HAS_NO_POLL_REFERENCE", accepted=True)

    async def health_check(self) -> ProviderHealth:
        # GET model metadata validates API-key and configured-model access without generation.
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.get(
                    f"{API_ROOT}/models/{self.model}",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                )
            if response.status_code == 200:
                return ProviderHealth(True, "healthy", "API key accepted; configured image model accessible.")
            if response.status_code == 429 or response.status_code >= 500:
                return ProviderHealth(False, "unavailable", "Provider temporarily unavailable.")
            return ProviderHealth(False, "unavailable", "API key or configured model access was rejected.")
        except httpx.HTTPError:
            return ProviderHealth(False, "unavailable", "Provider connectivity check failed.")
