"""
API 请求模型
"""

from models.req.database import DatabaseQuery
from models.req.pet_req import PetListRequest
from models.req.skill_list_req import SkillListRequest

__all__ = ["DatabaseQuery", "PetListRequest", "SkillListRequest"]
