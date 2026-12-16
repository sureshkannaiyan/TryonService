from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok", "service": "menmozhi-tryon"}


@router.get("/readyz")
async def readyz() -> dict[str, str]:
    return {"status": "ready"}
