"""
数据库引擎、会话管理
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import re
from typing import Generator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from models.base import Base

_DB_DIR = Path(__file__).parent.parent / "data"
_DB_FILENAME_PATTERN = re.compile(r"^roco_v(?P<version>.+)\.db$")


@dataclass(frozen=True)
class DatabaseInfo:
    """`data/` 目录中的数据库文件信息。"""

    key: str
    version: str
    filename: str
    path: Path


# 按数据库路径缓存 sessionmaker，避免重复建立引擎
_session_factories: dict[str, sessionmaker[Session]] = {}


def _extract_version(filename: str) -> str | None:
    match = _DB_FILENAME_PATTERN.match(filename)
    if match is None:
        return None
    return match.group("version")


def list_databases() -> list[DatabaseInfo]:
    """扫描 `data/` 目录中的所有版本化 SQLite 数据库。"""
    if not _DB_DIR.exists():
        return []

    databases: list[DatabaseInfo] = []
    for path in sorted(_DB_DIR.glob("*.db"), reverse=True):
        version = _extract_version(path.name)
        if version is None:
            continue
        databases.append(
            DatabaseInfo(
                key=path.name,
                version=version,
                filename=path.name,
                path=path,
            )
        )
    return databases


def resolve_database_path(database: str, *, must_exist: bool = True) -> Path:
    """将数据库文件名或版本号解析为实际路径。"""
    candidate = _DB_DIR / database
    if candidate.exists():
        return candidate
    if not must_exist and candidate.suffix == ".db":
        return candidate

    versioned = _DB_DIR / f"roco_v{database}.db"
    if versioned.exists():
        return versioned
    if not must_exist:
        return versioned

    raise FileNotFoundError(f"未找到数据库: {database}")


def _build_engine(db_path: Path) -> Engine:
    _DB_DIR.mkdir(exist_ok=True)
    engine = create_engine(f"sqlite:///{db_path}", echo=False)
    Base.metadata.create_all(engine)
    _ensure_schema(engine)
    return engine


def _ensure_schema(engine: Engine) -> None:
    """为旧版 SQLite 数据库补齐新增列。"""
    with engine.begin() as connection:
        for table_name in ("pets", "pets_boss"):
            table_exists = connection.exec_driver_sql(
                "SELECT name FROM sqlite_master WHERE type='table' AND name = ?",
                (table_name,),
            ).fetchone()
            if table_exists is None:
                continue

            pet_columns = {
                row[1]
                for row in connection.exec_driver_sql(f"PRAGMA table_info({table_name})").fetchall()
            }
            if "evolution_chain" not in pet_columns:
                connection.exec_driver_sql(
                    f"ALTER TABLE {table_name} ADD COLUMN evolution_chain VARCHAR NOT NULL DEFAULT '[]'"
                )
            if "is_final_form" not in pet_columns:
                connection.exec_driver_sql(
                    f"ALTER TABLE {table_name} ADD COLUMN is_final_form BOOLEAN NOT NULL DEFAULT 1"
                )


def get_session_factory(database: str, *, must_exist: bool = True) -> sessionmaker[Session]:
    """返回指定数据库的 SessionFactory（懒建立，带缓存）。"""
    db_path = resolve_database_path(database, must_exist=must_exist)
    cache_key = str(db_path.resolve())
    if cache_key not in _session_factories:
        engine = _build_engine(db_path)
        _session_factories[cache_key] = sessionmaker(engine, expire_on_commit=False)
    return _session_factories[cache_key]


@contextmanager
def get_session(database: str, *, must_exist: bool = True) -> Generator[Session, None, None]:
    """提供带自动提交/回滚的数据库会话上下文。

    用法::

        with get_session("roco_v1.0.0.db") as session:
            pet_dao = PetDAO(session)
            pet = pet_dao.get(1)
    """
    factory = get_session_factory(database, must_exist=must_exist)
    session: Session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
