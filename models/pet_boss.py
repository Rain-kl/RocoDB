"""
PetBoss 模型 - 首领精灵数据 ORM 定义
"""

from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base


class PetBoss(Base):
    __tablename__ = "pets_boss"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(nullable=False)
    primary_attrs: Mapped[str] = mapped_column(default="[]")
    race_total: Mapped[int] = mapped_column(default=0)
    hp: Mapped[int] = mapped_column(default=0)
    attack: Mapped[int] = mapped_column(default=0)
    magic_attack: Mapped[int] = mapped_column(default=0)
    defense: Mapped[int] = mapped_column(default=0)
    magic_defense: Mapped[int] = mapped_column(default=0)
    speed: Mapped[int] = mapped_column(default=0)
    trait: Mapped[str] = mapped_column(default="")
    innate_skills: Mapped[str] = mapped_column(default="[]")
    bloodline_skill: Mapped[str] = mapped_column(default="[]")
    extended_skills: Mapped[str] = mapped_column(default="[]")
    evolution_chain: Mapped[str] = mapped_column(default="[]")
    is_final_form: Mapped[bool] = mapped_column(default=True)

    def __repr__(self) -> str:
        return f"<PetBoss id={self.id} name={self.name!r}>"
