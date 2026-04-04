"""
Pet 模型 - 精灵数据 ORM 定义
"""

from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base


class Pet(Base):
    __tablename__ = "pets"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)  # 官方编号，非自增
    name: Mapped[str] = mapped_column(nullable=False)
    primary_attrs: Mapped[str] = mapped_column(default="[]")  # 主属性 JSON 数组
    race_total: Mapped[int] = mapped_column(default=0)  # 种族值总和
    hp: Mapped[int] = mapped_column(default=0)  # 生命
    attack: Mapped[int] = mapped_column(default=0)  # 物攻
    magic_attack: Mapped[int] = mapped_column(default=0)  # 魔攻
    defense: Mapped[int] = mapped_column(default=0)  # 物防
    magic_defense: Mapped[int] = mapped_column(default=0)  # 魔防
    speed: Mapped[int] = mapped_column(default=0)  # 速度
    trait: Mapped[str] = mapped_column(default="")  # 特性
    innate_skills: Mapped[str] = mapped_column(default="[]")  # 固有技能 ID JSON 数组
    bloodline_skill: Mapped[str] = mapped_column(default="[]")  # 血脉技能 ID JSON 数组
    extended_skills: Mapped[str] = mapped_column(default="[]")  # 可学技能石 ID JSON 数组
    evolution_chain: Mapped[str] = mapped_column(default="[]")  # 进化链名称 JSON 数组
    is_final_form: Mapped[bool] = mapped_column(default=True)  # 是否为最终形态

    def __repr__(self) -> str:
        return f"<Pet id={self.id} name={self.name!r}>"
