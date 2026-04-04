from __future__ import annotations

import orjson
from itemadapter import ItemAdapter
from loguru import logger
from pydantic import BaseModel, Field

from crawler.items import PetItem, SkillItem
from database.pet_boss_dao import PetBossDAO
from database.engine import get_session
from database.pet_dao import PetDAO
from database.skill_dao import SkillDAO


class SkillData(BaseModel):
    name: str
    attribute: str = ""
    power: int = 0
    cost: int = 0
    category: str = ""
    description: str = ""


class PetData(BaseModel):
    id: int
    name: str
    primary_attrs: str = Field(default="[]")
    race_total: int = 0
    hp: int = 0
    attack: int = 0
    magic_attack: int = 0
    defense: int = 0
    magic_defense: int = 0
    speed: int = 0
    trait: str = ""
    innate_skills: str = Field(default="[]")
    bloodline_skill: str = Field(default="[]")
    extended_skills: str = Field(default="[]")
    evolution_chain: str = Field(default="[]")
    is_final_form: bool = True


class DatabasePipeline:
    @classmethod
    def from_crawler(cls, crawler):
        pipeline = cls()
        pipeline.game_version = crawler.settings.get("GAME_VERSION", "0.1.0")
        return pipeline

    def open_spider(self, spider=None) -> None:
        self.session_context = get_session(self.game_version, must_exist=False)
        self.session = self.session_context.__enter__()
        self.skill_dao = SkillDAO(self.session)
        self.pet_dao = PetDAO(self.session)
        self.pet_boss_dao = PetBossDAO(self.session)
        logger.info("数据库 Pipeline 已打开，目标版本: {}", self.game_version)

    def close_spider(self, spider=None) -> None:
        if hasattr(self, "session_context"):
            self.session_context.__exit__(None, None, None)
            logger.info("数据库 Pipeline 已关闭，目标版本: {}", self.game_version)

    def process_item(self, item, spider=None):
        data = ItemAdapter(item).asdict()
        try:
            if isinstance(item, SkillItem):
                validated = SkillData.model_validate(data)
                saved = self.skill_dao.upsert(validated.model_dump())
                self.session.commit()
                logger.info("已写入技能: {} (id={})", saved.name, saved.id)
                return item

            if isinstance(item, PetItem):
                is_boss = bool(data.pop("is_boss", False))
                validated = PetData.model_validate(data)
                pet_dao = self.pet_boss_dao if is_boss else self.pet_dao
                saved = pet_dao.upsert(validated.model_dump())
                self.session.commit()
                logger.info("已写入{}精灵: {} (id={})", "首领" if is_boss else "原始", saved.name, saved.id)
                return item
        except Exception:
            self.session.rollback()
            raise

        logger.warning("收到未知 Item 类型: {}", type(item).__name__)
        return item


def dumps_json(data: list[str] | list[int]) -> str:
    return orjson.dumps(data).decode("utf-8")
