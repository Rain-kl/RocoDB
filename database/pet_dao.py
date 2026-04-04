"""
PetDAO - 精灵数据访问对象
"""

from __future__ import annotations

from sqlalchemy import func, select

from database.base_dao import BaseDAO
from models.pet import Pet


class PetDAO(BaseDAO[Pet]):
    model = Pet

    def _build_search_stmt(
        self,
        *,
        name: str | None = None,
        primary_attr: str | None = None,
        min_race_total: int | None = None,
    ):
        stmt = select(Pet)
        if name:
            stmt = stmt.where(Pet.name.contains(name))
        if primary_attr:
            stmt = stmt.where(Pet.primary_attrs.contains(primary_attr))
        if min_race_total is not None:
            stmt = stmt.where(Pet.race_total >= min_race_total)
        return stmt

    def get_by_name(self, name: str) -> Pet | None:
        """按精灵名称精确查询。"""
        stmt = select(Pet).where(Pet.name == name)
        return self.session.scalar(stmt)

    def get_existing_names(self) -> set[str]:
        """返回数据库中已有的精灵名称集合。"""
        rows = self.session.execute(select(Pet.name)).all()
        return {name for (name,) in rows if name}

    def search(
        self,
        *,
        name: str | None = None,
        primary_attr: str | None = None,
        min_race_total: int | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Pet]:
        """多条件组合查询精灵列表。

        :param name: 名称模糊匹配（contains）
        :param primary_attr: 主属性包含匹配（JSON 字符串 contains）
        :param min_race_total: 种族值总和下限
        """
        stmt = self._build_search_stmt(
            name=name,
            primary_attr=primary_attr,
            min_race_total=min_race_total,
        )
        return list(self.session.scalars(stmt.offset(skip).limit(limit)))

    def search_count(
        self,
        *,
        name: str | None = None,
        primary_attr: str | None = None,
        min_race_total: int | None = None,
    ) -> int:
        """返回当前筛选条件下的记录总数。"""
        stmt = self._build_search_stmt(
            name=name,
            primary_attr=primary_attr,
            min_race_total=min_race_total,
        )
        count_stmt = select(func.count()).select_from(stmt.subquery())
        return self.session.scalar(count_stmt) or 0
