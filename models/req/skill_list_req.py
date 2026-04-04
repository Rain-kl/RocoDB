from pydantic import Field

from models.req import DatabaseQuery


class SkillListRequest(DatabaseQuery):
    name: str | None = None
    attribute: str | None = None
    category: str | None = None
    skip: int = Field(default=0, ge=0)
    limit: int = Field(default=50, ge=1, le=200)
