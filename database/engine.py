"""
数据库引擎、会话管理
"""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Generator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from models.base import Base

_DB_DIR = Path(__file__).parent.parent / "data"

# 按版本号缓存 sessionmaker，避免重复建立引擎
_session_factories: dict[str, sessionmaker[Session]] = {}


def _build_engine(game_version: str) -> Engine:
    _DB_DIR.mkdir(exist_ok=True)
    db_path = _DB_DIR / f"roco_v{game_version}.db"
    engine = create_engine(f"sqlite:///{db_path}", echo=False)
    Base.metadata.create_all(engine)
    return engine


def get_session_factory(game_version: str) -> sessionmaker[Session]:
    """返回指定版本的 SessionFactory（懒建立，带缓存）。"""
    if game_version not in _session_factories:
        engine = _build_engine(game_version)
        _session_factories[game_version] = sessionmaker(engine, expire_on_commit=False)
    return _session_factories[game_version]


@contextmanager
def get_session(game_version: str) -> Generator[Session, None, None]:
    """提供带自动提交/回滚的数据库会话上下文。

    用法::

        with get_session("1.0.0") as session:
            pet_dao = PetDAO(session)
            pet = pet_dao.get(1)
    """
    factory = get_session_factory(game_version)
    session: Session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
