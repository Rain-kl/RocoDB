from typing import Any

from pydantic import BaseModel, ConfigDict


class ListResponse(BaseModel):
    database: str
    total: int
    items: list[Any]
