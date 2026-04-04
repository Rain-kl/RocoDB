"""
SkillDAO - 技能数据访问对象
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select

from database.base_dao import BaseDAO
from models.skill import Skill


class SkillDAO(BaseDAO[Skill]):
    model = Skill

    def get_by_name(self, name: str) -> Skill | None:
        """按技能名称精确查询。"""
        stmt = select(Skill).where(Skill.name == name)
        return self.session.scalar(stmt)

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
