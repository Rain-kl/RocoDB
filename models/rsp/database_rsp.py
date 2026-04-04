from pydantic import BaseModel


class DatabaseResponse(BaseModel):
    key: str
    version: str
    filename: str
    pet_count: int
    skill_count: int
