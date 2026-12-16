"""Public API route contracts. Execution orchestration is added in the job-service phase."""
from fastapi import APIRouter, Header, HTTPException

from app.schemas.public import TryOnSubmitRequest

router = APIRouter(prefix="/v1/tryons", tags=["try-ons"])


@router.post("")
async def submit_tryon(
    payload: TryOnSubmitRequest,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    authorization: str | None = Header(default=None),
) -> dict[str, str]:
    # Authentication, asset ownership validation, hit reservation and RQ enqueue
    # must be wired together before enabling this endpoint.
    if not authorization:
        raise HTTPException(status_code=401, detail={"code": "INVALID_API_KEY"})
    if not idempotency_key.strip():
        raise HTTPException(status_code=400, detail={"code": "IDEMPOTENCY_KEY_REQUIRED"})
    raise HTTPException(status_code=501, detail={"code": "TRYON_PIPELINE_NOT_CONFIGURED"})
