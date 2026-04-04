from models.req import DatabaseQuery
from pydantic import Field


class PetListRequest(DatabaseQuery):
    name: str | None = None
    primary_attr: str | None = None
    min_race_total: int | None = Field(default=None, ge=0)
    skip: int = Field(default=0, ge=0)
    limit: int = Field(default=50, ge=1, le=200)
