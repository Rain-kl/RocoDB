"""
Skill 模型 - 技能数据 ORM 定义
"""

from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(nullable=False, unique=True)
    attribute: Mapped[str] = mapped_column(default="")   # 属性（冰系、火系等）
    power: Mapped[int] = mapped_column(default=0)         # 威力
    cost: Mapped[int] = mapped_column(default=0)          # 能耗
    category: Mapped[str] = mapped_column(default="")    # 类别（物攻、魔攻等）
    description: Mapped[str] = mapped_column(default="") # 技能效果描述

    def __repr__(self) -> str:
        return f"<Skill id={self.id} name={self.name!r}>"
