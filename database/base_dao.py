"""
BaseDAO - 通用泛型 CRUD 基类
"""

from __future__ import annotations

from typing import Any, Generic, TypeVar

from sqlalchemy import func, select
from sqlalchemy.orm import Session

T = TypeVar("T")


class BaseDAO(Generic[T]):
    """通用 CRUD 基类。

    子类须声明 ``model`` 类属性以绑定具体 ORM 模型::

        class PetDAO(BaseDAO[Pet]):
            model = Pet
    """

    model: type[T]

    def __init__(self, session: Session) -> None:
        self.session = session

    # ------------------------------------------------------------------
    # 基础查询
    # ------------------------------------------------------------------

    def get(self, pk: int) -> T | None:
        """按主键查询单条记录，不存在则返回 None。"""
        return self.session.get(self.model, pk)

    def get_all(self, *, skip: int = 0, limit: int = 100) -> list[T]:
        """分页查询全部记录。"""
        stmt = select(self.model).offset(skip).limit(limit)
        return list(self.session.scalars(stmt))

    def count(self) -> int:
        """返回表中总记录数。"""
        stmt = select(func.count()).select_from(self.model)
        return self.session.scalar(stmt) or 0

    # ------------------------------------------------------------------
    # 写操作
    # ------------------------------------------------------------------

    def create(self, data: dict[str, Any]) -> T:
        """插入新记录并 flush（事务由调用方提交）。"""
        obj = self.model(**data)
        self.session.add(obj)
        self.session.flush()
        return obj

    def upsert(self, data: dict[str, Any]) -> T:
        """按主键插入或更新记录（适合爬虫 Pipeline 批量写入）。

        主键值缺失时直接 create。
        """
        pk_col = self.model.__mapper__.primary_key[0]
        pk_val = data.get(pk_col.name)
        obj = self.session.get(self.model, pk_val) if pk_val is not None else None
        if obj is None:
            return self.create(data)
        for k, v in data.items():
            setattr(obj, k, v)
        self.session.flush()
        return obj

    def update(self, pk: int, data: dict[str, Any]) -> T | None:
        """按主键更新指定字段，记录不存在返回 None。"""
        obj = self.session.get(self.model, pk)
        if obj is None:
            return None
        for k, v in data.items():
            setattr(obj, k, v)
        self.session.flush()
        return obj

    def delete(self, pk: int) -> bool:
        """按主键删除记录，返回是否成功。"""
        obj = self.session.get(self.model, pk)
        if obj is None:
            return False
        self.session.delete(obj)
        self.session.flush()
        return True
