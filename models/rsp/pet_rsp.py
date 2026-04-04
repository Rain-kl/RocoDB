from pydantic import BaseModel, ConfigDict


class PetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    primary_attrs: list[str]
    race_total: int
    hp: int
    attack: int
    magic_attack: int
    defense: int
    magic_defense: int
    speed: int
    trait: str
    innate_skills: list[int]
    bloodline_skill: list[int]
    extended_skills: list[int]
    evolution_chain: list[str]
    is_final_form: bool
