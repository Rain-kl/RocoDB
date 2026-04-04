"""
SQLAlchemy DeclarativeBase 定义，供各 ORM 模型共享
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
