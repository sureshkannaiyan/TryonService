"""Public schemas deliberately exclude provider references and internal costs."""
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class TryOnSubmitRequest(BaseModel):
    person_asset_id: str
    garment_asset_ids: list[str] = Field(min_length=1, max_length=6)
    profile: str = "apparel.standard"
    external_reference: str | None = Field(default=None, max_length=120)


class TryOnSubmitResponse(BaseModel):
    job_id: str
    status: str
    status_url: str
    hits_reserved: int


class TryOnJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    job_id: str
    status: str
    hits_consumed: int
    created_at: datetime
    completed_at: datetime | None = None
    result_url: str | None = None
    error_code: str | None = None
