"""
PetBossDAO - 首领精灵数据访问对象
"""

from __future__ import annotations

from sqlalchemy import func, select

from database.base_dao import BaseDAO
from models.pet_boss import PetBoss


class PetBossDAO(BaseDAO[PetBoss]):
    model = PetBoss

    def _build_search_stmt(
        self,
        *,
        name: str | None = None,
        primary_attr: str | None = None,
        min_race_total: int | None = None,
    ):
        stmt = select(PetBoss)
        if name:
            stmt = stmt.where(PetBoss.name.contains(name))
        if primary_attr:
            stmt = stmt.where(PetBoss.primary_attrs.contains(primary_attr))
        if min_race_total is not None:
            stmt = stmt.where(PetBoss.race_total >= min_race_total)
        return stmt

    def get_by_name(self, name: str) -> PetBoss | None:
        stmt = select(PetBoss).where(PetBoss.name == name)
        return self.session.scalar(stmt)

    def get_existing_names(self) -> set[str]:
        rows = self.session.execute(select(PetBoss.name)).all()
        return {name for (name,) in rows if name}

    def search(
        self,
        *,
        name: str | None = None,
        primary_attr: str | None = None,
        min_race_total: int | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[PetBoss]:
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
        stmt = self._build_search_stmt(
            name=name,
            primary_attr=primary_attr,
            min_race_total=min_race_total,
        )
        count_stmt = select(func.count()).select_from(stmt.subquery())
        return self.session.scalar(count_stmt) or 0
