"""
FastAPI 应用入口
"""

from fastapi import FastAPI

from api import router

app = FastAPI(
    title="RocoDB API",
    description="洛克王国数据管理接口，支持动态选择 data/ 目录下的 SQLite 数据库。",
    version="0.2.0",
)
app.include_router(router)
