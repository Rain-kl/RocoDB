"""
Streamlit Web 界面
"""

from __future__ import annotations

import csv
import os
from pathlib import Path
import sys
from typing import Any
from datetime import datetime

import orjson
import streamlit as st
import streamlit.runtime

from database.engine import get_session, list_databases
from database.pet_boss_dao import PetBossDAO
from database.pet_dao import PetDAO
from database.skill_dao import SkillDAO
from models.pet import Pet
from models.pet_boss import PetBoss
from models.skill import Skill

PAGE_SIZE = 100
EXPORT_DIR = Path(__file__).parent / "exports"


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
        "evolution_chain": " -> ".join(_loads_json_list(pet.evolution_chain)),
        "is_final_form": "是" if pet.is_final_form else "否",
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


def _skill_ids_to_names(skill_ids: list[int], skill_id_to_name: dict[int, str]) -> str:
    return " / ".join(skill_id_to_name.get(skill_id, f"未知技能({skill_id})") for skill_id in skill_ids)


def _pet_to_export_row(pet: Pet | PetBoss, skill_id_to_name: dict[int, str]) -> dict[str, Any]:
    primary_attrs = _loads_json_list(pet.primary_attrs)
    innate_skill_ids = _loads_json_list(pet.innate_skills)
    bloodline_skill_ids = _loads_json_list(pet.bloodline_skill)
    extended_skill_ids = _loads_json_list(pet.extended_skills)
    return {
        "id": pet.id,
        "name": pet.name,
        "primary_attrs": " / ".join(primary_attrs),
        "evolution_chain": " -> ".join(_loads_json_list(pet.evolution_chain)),
        "is_final_form": "是" if pet.is_final_form else "否",
        "race_total": pet.race_total,
        "hp": pet.hp,
        "attack": pet.attack,
        "magic_attack": pet.magic_attack,
        "defense": pet.defense,
        "magic_defense": pet.magic_defense,
        "speed": pet.speed,
        "trait": pet.trait,
        "innate_skills": _skill_ids_to_names(innate_skill_ids, skill_id_to_name),
        "bloodline_skill": _skill_ids_to_names(bloodline_skill_ids, skill_id_to_name),
        "extended_skills": _skill_ids_to_names(extended_skill_ids, skill_id_to_name),
    }


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys()) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        if fieldnames:
            writer.writeheader()
            writer.writerows(rows)


def export_database(database: str, export_type: str, *, only_final_form: bool = False) -> list[Path]:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    exported_paths: list[Path] = []

    with get_session(database) as session:
        pet_dao = PetDAO(session)
        pet_boss_dao = PetBossDAO(session)
        skill_dao = SkillDAO(session)

        skill_total = skill_dao.count()
        pet_total = pet_dao.count()
        pet_boss_total = pet_boss_dao.count()
        skills = skill_dao.search(limit=max(skill_total, 1))
        skill_rows = [_skill_to_row(skill) for skill in skills]
        skill_id_to_name = skill_dao.get_id_to_name_map()

        pets = pet_dao.search(limit=max(pet_total, 1))
        boss_pets = pet_boss_dao.search(limit=max(pet_boss_total, 1))
        if only_final_form:
            pets = [pet for pet in pets if pet.is_final_form]
            boss_pets = [pet for pet in boss_pets if pet.is_final_form]
        pet_rows = [_pet_to_export_row(pet, skill_id_to_name) for pet in pets]
        boss_pet_rows = [_pet_to_export_row(pet, skill_id_to_name) for pet in boss_pets]

    if export_type in {"pets", "all"}:
        pet_path = EXPORT_DIR / f"{Path(database).stem}_pets_{timestamp}.csv"
        _write_csv(pet_path, pet_rows)
        exported_paths.append(pet_path)

    if export_type in {"boss", "all"}:
        boss_pet_path = EXPORT_DIR / f"{Path(database).stem}_pets_boss_{timestamp}.csv"
        _write_csv(boss_pet_path, boss_pet_rows)
        exported_paths.append(boss_pet_path)

    if export_type in {"skills", "all"}:
        skill_path = EXPORT_DIR / f"{Path(database).stem}_skills_{timestamp}.csv"
        _write_csv(skill_path, skill_rows)
        exported_paths.append(skill_path)

    return exported_paths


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
        "evolution_chain": _loads_json_list(pet.evolution_chain),
        "is_final_form": pet.is_final_form,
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


@st.dialog("导出数据")
def export_dialog(database: str) -> None:
    st.write("选择导出范围。导出会生成当前数据库的完整 CSV 文件，精灵技能字段会自动转换为技能名。")
    export_type = st.radio(
        "导出内容",
        options=["pets", "boss", "skills", "all"],
        format_func=lambda value: {
            "pets": "仅导出精灵",
            "boss": "仅导出首领精灵",
            "skills": "仅导出技能",
            "all": "全部导出",
        }[value],
        horizontal=True,
    )
    only_final_form = st.checkbox(
        "仅导出最终形态",
        value=False,
        disabled=export_type == "skills",
        help="对原始精灵、首领精灵和全部导出中的宠物部分生效。",
    )
    if st.button("开始导出", type="primary", width="stretch"):
        exported_paths = export_database(database, export_type, only_final_form=only_final_form)
        if not exported_paths:
            st.warning("没有生成任何导出文件。")
            return
        st.success("导出完成。")
        for path in exported_paths:
            st.write(f"已导出: `{path}`")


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
        key="selected_database",
    )
    selected_meta = next(item for item in database_options if item["key"] == selected_db)

    top_left, top_middle, top_right, top_action = st.columns([1, 1, 1, 1])
    col1, col2, col3 = top_left, top_middle, top_right
    col1.metric("当前版本", selected_meta["version"])
    col2.metric("精灵数量", selected_meta["pet_count"])
    col3.metric("技能数量", selected_meta["skill_count"])
    if top_action.button("导出数据", type="primary", width="stretch"):
        export_dialog(selected_db)

    pets_tab, pet_detail_tab, skills_tab, skill_detail_tab = st.tabs(["精灵列表", "精灵详情", "技能列表", "技能详情"])

    with pets_tab:
        left, middle, right = st.columns(3)
        pet_name = left.text_input("精灵名称搜索", key="pet_name_search")
        pet_attr = middle.text_input("主属性筛选", key="pet_attr_filter")
        min_race_total = right.number_input("最低种族值总和", min_value=0, value=0, step=10, key="pet_min_race")
        pet_page = st.number_input("页码", min_value=1, value=1, step=1, key="pets_page")

        pet_result = load_pets(selected_db, pet_name.strip(), pet_attr.strip(), int(min_race_total), int(pet_page))
        st.caption(
            f"当前第 {pet_result['current_page']} / {pet_result['total_pages']} 页，"
            f"共 {pet_result['total']} 条，每页 {PAGE_SIZE} 条"
        )
        st.dataframe(pet_result["items"], width="stretch", hide_index=True)

    with pet_detail_tab:
        pet_id = st.number_input("输入精灵 ID", min_value=1, value=1, step=1, key="pet_detail_id")
        pet_detail = load_pet_detail(selected_db, int(pet_id))
        if pet_detail is None:
            st.warning("未找到对应精灵。")
        else:
            st.json(pet_detail, expanded=True)

    with skills_tab:
        left, middle, right = st.columns(3)
        skill_name = left.text_input("技能名称搜索", key="skill_name_search")
        skill_attr = middle.text_input("技能属性筛选", key="skill_attr_filter")
        skill_category = right.text_input("技能类别筛选", key="skill_category_filter")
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
        skill_id = st.number_input("输入技能 ID", min_value=1, value=1, step=1, key="skill_detail_id")
        skill_detail = load_skill_detail(selected_db, int(skill_id))
        if skill_detail is None:
            st.warning("未找到对应技能。")
        else:
            st.json(skill_detail, expanded=True)


if __name__ == "__main__":
    render_app()
