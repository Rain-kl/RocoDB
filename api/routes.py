"""
FastAPI 路由定义
"""

from __future__ import annotations

from typing import Annotated, Any

import orjson
from fastapi import APIRouter, Depends, HTTPException

from database.engine import get_session, list_databases
from database.pet_dao import PetDAO
from database.skill_dao import SkillDAO
from models.pet import Pet
from models.req import DatabaseQuery, PetListRequest, SkillListRequest
from models.rsp import DatabaseResponse, ListResponse, PetResponse, SkillResponse
from models.skill import Skill

router = APIRouter()


def _loads_json_list(raw: str) -> list[Any]:
    if not raw:
        return []
    return list(orjson.loads(raw))


def _serialize_pet(pet: Pet) -> PetResponse:
    return PetResponse(
        id=pet.id,
        name=pet.name,
        primary_attrs=_loads_json_list(pet.primary_attrs),
        race_total=pet.race_total,
        hp=pet.hp,
        attack=pet.attack,
        magic_attack=pet.magic_attack,
        defense=pet.defense,
        magic_defense=pet.magic_defense,
        speed=pet.speed,
        trait=pet.trait,
        innate_skills=_loads_json_list(pet.innate_skills),
        bloodline_skill=_loads_json_list(pet.bloodline_skill),
        extended_skills=_loads_json_list(pet.extended_skills),
        evolution_chain=_loads_json_list(pet.evolution_chain),
        is_final_form=pet.is_final_form,
    )


def _serialize_skill(skill: Skill) -> SkillResponse:
    return SkillResponse.model_validate(skill)


def _get_default_database() -> str:
    databases = list_databases()
    if not databases:
        raise HTTPException(status_code=404, detail="data/ 目录下没有可用数据库")
    return databases[0].key


def _ensure_database(database: str | None) -> str:
    return database or _get_default_database()


def _list_pets(request: PetListRequest) -> ListResponse:
    selected_db = _ensure_database(request.db)
    try:
        with get_session(selected_db) as session:
            pet_dao = PetDAO(session)
            pets = pet_dao.search(
                name=request.name,
                primary_attr=request.primary_attr,
                min_race_total=request.min_race_total,
                skip=request.skip,
                limit=request.limit,
            )
            return ListResponse(
                database=selected_db,
                total=pet_dao.count(),
                items=[_serialize_pet(pet).model_dump() for pet in pets],
            )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


def _list_skills(request: SkillListRequest) -> ListResponse:
    selected_db = _ensure_database(request.db)
    try:
        with get_session(selected_db) as session:
            skill_dao = SkillDAO(session)
            skills = skill_dao.search(
                name=request.name,
                attribute=request.attribute,
                category=request.category,
                skip=request.skip,
                limit=request.limit,
            )
            return ListResponse(
                database=selected_db,
                total=skill_dao.count(),
                items=[_serialize_skill(skill).model_dump() for skill in skills],
            )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/databases", response_model=list[DatabaseResponse])
def get_databases() -> list[DatabaseResponse]:
    databases = list_databases()
    responses: list[DatabaseResponse] = []
    for info in databases:
        with get_session(info.key) as session:
            pet_dao = PetDAO(session)
            skill_dao = SkillDAO(session)
            responses.append(
                DatabaseResponse(
                    key=info.key,
                    version=info.version,
                    filename=info.filename,
                    pet_count=pet_dao.count(),
                    skill_count=skill_dao.count(),
                )
            )
    return responses


@router.get("/pets", response_model=ListResponse)
def get_pets(
    request: Annotated[PetListRequest, Depends()],
) -> ListResponse:
    return _list_pets(request)


@router.get("/pets/{pet_id}", response_model=PetResponse)
def get_pet(
    pet_id: int,
    query: Annotated[DatabaseQuery, Depends()],
) -> PetResponse:
    selected_db = _ensure_database(query.db)
    try:
        with get_session(selected_db) as session:
            pet = PetDAO(session).get(pet_id)
            if pet is None:
                raise HTTPException(status_code=404, detail=f"未找到精灵: {pet_id}")
            return _serialize_pet(pet)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/skills", response_model=ListResponse)
def get_skills(
    request: Annotated[SkillListRequest, Depends()],
) -> ListResponse:
    return _list_skills(request)


@router.get("/skills/{skill_id}", response_model=SkillResponse)
def get_skill(
    skill_id: int,
    query: Annotated[DatabaseQuery, Depends()],
) -> SkillResponse:
    selected_db = _ensure_database(query.db)
    try:
        with get_session(selected_db) as session:
            skill = SkillDAO(session).get(skill_id)
            if skill is None:
                raise HTTPException(status_code=404, detail=f"未找到技能: {skill_id}")
            return _serialize_skill(skill)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
