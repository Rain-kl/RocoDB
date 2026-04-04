"""
Streamlit Web 界面
"""

from __future__ import annotations

import os
from pathlib import Path
import sys
from typing import Any

import orjson
import streamlit as st
import streamlit.runtime

from database.engine import get_session, list_databases
from database.pet_dao import PetDAO
from database.skill_dao import SkillDAO
from models.pet import Pet
from models.skill import Skill

PAGE_SIZE = 100


if __name__ == "__main__" and not streamlit.runtime.exists():
    script_path = str(Path(__file__).resolve())
    os.execv(sys.executable, [sys.executable, "-m", "streamlit", "run", script_path, *sys.argv[1:]])


def _loads_json_list(raw: str) -> list[Any]:
    if not raw:
        return []
    return list(orjson.loads(raw))


def _pet_to_row(pet: Pet) -> dict[str, Any]:
    return {
        "id": pet.id,
        "name": pet.name,
        "primary_attrs": " / ".join(_loads_json_list(pet.primary_attrs)),
        "race_total": pet.race_total,
        "hp": pet.hp,
        "attack": pet.attack,
        "magic_attack": pet.magic_attack,
        "defense": pet.defense,
        "magic_defense": pet.magic_defense,
        "speed": pet.speed,
        "trait": pet.trait,
    }


def _skill_to_row(skill: Skill) -> dict[str, Any]:
    return {
        "id": skill.id,
        "name": skill.name,
        "attribute": skill.attribute,
        "power": skill.power,
        "cost": skill.cost,
        "category": skill.category,
        "description": skill.description,
    }


@st.cache_data(show_spinner=False)
def load_database_options() -> list[dict[str, Any]]:
    options: list[dict[str, Any]] = []
    for info in list_databases():
        with get_session(info.key) as session:
            options.append(
                {
                    "key": info.key,
                    "filename": info.filename,
                    "version": info.version,
                    "pet_count": PetDAO(session).count(),
                    "skill_count": SkillDAO(session).count(),
                }
            )
    return options


@st.cache_data(show_spinner=False)
def load_pets(
    database: str,
    name: str,
    primary_attr: str,
    min_race_total: int,
    page: int,
    page_size: int = PAGE_SIZE,
) -> dict[str, Any]:
    with get_session(database) as session:
        pet_dao = PetDAO(session)
        total = pet_dao.search_count(
            name=name or None,
            primary_attr=primary_attr or None,
            min_race_total=min_race_total if min_race_total > 0 else None,
        )
        total_pages = max(1, (total + page_size - 1) // page_size)
        current_page = min(max(page, 1), total_pages)
        pets = pet_dao.search(
            name=name or None,
            primary_attr=primary_attr or None,
            min_race_total=min_race_total if min_race_total > 0 else None,
            skip=(current_page - 1) * page_size,
            limit=page_size,
        )
    return {
        "total": total,
        "total_pages": total_pages,
        "current_page": current_page,
        "items": [_pet_to_row(pet) for pet in pets],
    }


@st.cache_data(show_spinner=False)
def load_pet_detail(database: str, pet_id: int) -> dict[str, Any] | None:
    with get_session(database) as session:
        pet = PetDAO(session).get(pet_id)
    if pet is None:
        return None
    return {
        "id": pet.id,
        "name": pet.name,
        "primary_attrs": _loads_json_list(pet.primary_attrs),
        "race_total": pet.race_total,
        "trait": pet.trait,
        "stats": {
            "hp": pet.hp,
            "attack": pet.attack,
            "magic_attack": pet.magic_attack,
            "defense": pet.defense,
            "magic_defense": pet.magic_defense,
            "speed": pet.speed,
        },
        "innate_skills": _loads_json_list(pet.innate_skills),
        "bloodline_skill": _loads_json_list(pet.bloodline_skill),
        "extended_skills": _loads_json_list(pet.extended_skills),
    }


@st.cache_data(show_spinner=False)
def load_skills(
    database: str,
    name: str,
    attribute: str,
    category: str,
    page: int,
    page_size: int = PAGE_SIZE,
) -> dict[str, Any]:
    with get_session(database) as session:
        skill_dao = SkillDAO(session)
        total = skill_dao.search_count(
            name=name or None,
            attribute=attribute or None,
            category=category or None,
        )
        total_pages = max(1, (total + page_size - 1) // page_size)
        current_page = min(max(page, 1), total_pages)
        skills = skill_dao.search(
            name=name or None,
            attribute=attribute or None,
            category=category or None,
            skip=(current_page - 1) * page_size,
            limit=page_size,
        )
    return {
        "total": total,
        "total_pages": total_pages,
        "current_page": current_page,
        "items": [_skill_to_row(skill) for skill in skills],
    }


@st.cache_data(show_spinner=False)
def load_skill_detail(database: str, skill_id: int) -> dict[str, Any] | None:
    with get_session(database) as session:
        skill = SkillDAO(session).get(skill_id)
    if skill is None:
        return None
    return _skill_to_row(skill)


def render_app() -> None:
    st.set_page_config(page_title="RocoDB", page_icon="R", layout="wide")
    st.title("RocoDB 数据管理")

    database_options = load_database_options()
    if not database_options:
        st.error("未在 data/ 目录中发现可用的 SQLite 数据库。")
        st.stop()

    labels = {
        item["key"]: f'{item["filename"]}  |  精灵 {item["pet_count"]}  |  技能 {item["skill_count"]}'
        for item in database_options
    }
    selected_db = st.selectbox(
        "选择数据库",
        options=[item["key"] for item in database_options],
        format_func=lambda key: labels[key],
    )
    selected_meta = next(item for item in database_options if item["key"] == selected_db)

    col1, col2, col3 = st.columns(3)
    col1.metric("当前版本", selected_meta["version"])
    col2.metric("精灵数量", selected_meta["pet_count"])
    col3.metric("技能数量", selected_meta["skill_count"])

    pets_tab, pet_detail_tab, skills_tab, skill_detail_tab = st.tabs(["精灵列表", "精灵详情", "技能列表", "技能详情"])

    with pets_tab:
        left, middle, right = st.columns(3)
        pet_name = left.text_input("精灵名称搜索")
        pet_attr = middle.text_input("主属性筛选")
        min_race_total = right.number_input("最低种族值总和", min_value=0, value=0, step=10)
        pet_page = st.number_input("页码", min_value=1, value=1, step=1, key="pets_page")

        pet_result = load_pets(selected_db, pet_name.strip(), pet_attr.strip(), int(min_race_total), int(pet_page))
        st.caption(
            f"当前第 {pet_result['current_page']} / {pet_result['total_pages']} 页，"
            f"共 {pet_result['total']} 条，每页 {PAGE_SIZE} 条"
        )
        st.dataframe(pet_result["items"], width="stretch", hide_index=True)

    with pet_detail_tab:
        pet_id = st.number_input("输入精灵 ID", min_value=1, value=1, step=1)
        pet_detail = load_pet_detail(selected_db, int(pet_id))
        if pet_detail is None:
            st.warning("未找到对应精灵。")
        else:
            st.json(pet_detail, expanded=True)

    with skills_tab:
        left, middle, right = st.columns(3)
        skill_name = left.text_input("技能名称搜索")
        skill_attr = middle.text_input("技能属性筛选")
        skill_category = right.text_input("技能类别筛选")
        skill_page = st.number_input("页码", min_value=1, value=1, step=1, key="skills_page")

        skill_result = load_skills(
            selected_db,
            skill_name.strip(),
            skill_attr.strip(),
            skill_category.strip(),
            int(skill_page),
        )
        st.caption(
            f"当前第 {skill_result['current_page']} / {skill_result['total_pages']} 页，"
            f"共 {skill_result['total']} 条，每页 {PAGE_SIZE} 条"
        )
        st.dataframe(skill_result["items"], width="stretch", hide_index=True)

    with skill_detail_tab:
        skill_id = st.number_input("输入技能 ID", min_value=1, value=1, step=1)
        skill_detail = load_skill_detail(selected_db, int(skill_id))
        if skill_detail is None:
            st.warning("未找到对应技能。")
        else:
            st.json(skill_detail, expanded=True)


if __name__ == "__main__":
    render_app()
