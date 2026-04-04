"""
数据库相关请求模型
"""

from pydantic import BaseModel


class DatabaseQuery(BaseModel):
    db: str | None = None
