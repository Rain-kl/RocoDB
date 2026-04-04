"""
SkillDAO - 技能数据访问对象
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, select

from database.base_dao import BaseDAO
from models.skill import Skill


class SkillDAO(BaseDAO[Skill]):
    model = Skill

    def _build_search_stmt(
        self,
        *,
        name: str | None = None,
        attribute: str | None = None,
        category: str | None = None,
    ):
        stmt = select(Skill)
        if name:
            stmt = stmt.where(Skill.name.contains(name))
        if attribute:
            stmt = stmt.where(Skill.attribute == attribute)
        if category:
            stmt = stmt.where(Skill.category == category)
        return stmt

    def get_by_name(self, name: str) -> Skill | None:
        """按技能名称精确查询。"""
        stmt = select(Skill).where(Skill.name == name)
        return self.session.scalar(stmt)

    def get_existing_names(self) -> set[str]:
        """返回数据库中已有的技能名称集合。"""
        rows = self.session.execute(select(Skill.name)).all()
        return {name for (name,) in rows if name}

    def search(
        self,
        *,
        name: str | None = None,
        attribute: str | None = None,
        category: str | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Skill]:
        """多条件组合查询技能列表。"""
        stmt = self._build_search_stmt(
            name=name,
            attribute=attribute,
            category=category,
        )
        return list(self.session.scalars(stmt.offset(skip).limit(limit)))

    def search_count(
        self,
        *,
        name: str | None = None,
        attribute: str | None = None,
        category: str | None = None,
    ) -> int:
        """返回当前筛选条件下的记录总数。"""
        stmt = self._build_search_stmt(
            name=name,
            attribute=attribute,
            category=category,
        )
        count_stmt = select(func.count()).select_from(stmt.subquery())
        return self.session.scalar(count_stmt) or 0

    def upsert(self, data: dict[str, Any]) -> Skill:
        """以 name 为唯一键进行插入或更新（技能 id 为自增，不依赖主键 upsert）。"""
        name = data.get("name")
        obj = self.get_by_name(name) if name else None
        if obj is None:
            return self.create(data)
        for k, v in data.items():
            if k != "id":  # 保留自增 id，不覆盖
                setattr(obj, k, v)
        self.session.flush()
        return obj

    def get_name_to_id_map(self) -> dict[str, int]:
        """返回 {技能名: id} 映射，供 pet_spider 将技能名解析为 ID 使用。"""
        rows = self.session.execute(select(Skill.name, Skill.id)).all()
        return {name: skill_id for name, skill_id in rows}

    def get_id_to_name_map(self) -> dict[int, str]:
        """返回 {技能 id: 技能名} 映射，供导出或展示时反查使用。"""
        rows = self.session.execute(select(Skill.id, Skill.name)).all()
        return {skill_id: name for skill_id, name in rows}
