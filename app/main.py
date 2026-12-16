from fastapi import FastAPI

app = FastAPI(title="Menmozhi TryOn API", version="0.1.0")


@app.get("/healthz", tags=["health"])
async def healthz() -> dict[str, str]:
    return {"status": "ok", "service": "menmozhi-tryon"}


@app.get("/readyz", tags=["health"])
async def readyz() -> dict[str, str]:
    # Database and Redis readiness checks will be wired in with infrastructure.
    return {"status": "ready"}
