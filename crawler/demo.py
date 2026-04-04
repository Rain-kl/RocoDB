import re
from typing import Any, Callable

import orjson
import requests
from lxml import etree
from loguru import logger

BASE_URL = "https://wiki.biligame.com"


def _normalize_text_list(values: list[str]) -> list[str]:
    return [value.strip() for value in values if value and value.strip()]


def _first_text(node: etree._Element, xpath: str, default: str = "") -> str:
    values = _normalize_text_list(node.xpath(xpath))
    return values[0] if values else default


def _parse_int(value: str, default: int = 0) -> int:
    match = re.search(r"-?\d+", value or "")
    return int(match.group()) if match else default


def _to_absolute_url(url: str) -> str:
    return f"{BASE_URL}{url}" if url.startswith("/") else url


def _get_html_root(url: str) -> etree._Element:
    rsp = requests.get(_to_absolute_url(url), timeout=30)
    rsp.raise_for_status()
    return etree.HTML(rsp.content)


def _extract_skill_names(root: etree._Element, tab_title: str) -> list[str]:
    xpath = (
        '//div[contains(@class, "tabbertab") and @title=$tab_title]'
        '//div[contains(@class, "rocom_sprite_skillName")]/text()'
    )
    return _normalize_text_list(root.xpath(xpath, tab_title=tab_title))


def _resolve_skill_ids(
    skill_names: list[str],
    skill_name_to_id: dict[str, int] | Callable[[str], int | None] | None,
) -> list[int]:
    if skill_name_to_id is None:
        return []

    resolved_skill_ids: list[int] = []
    for skill_name in skill_names:
        skill_id = (
            skill_name_to_id(skill_name)
            if callable(skill_name_to_id)
            else skill_name_to_id.get(skill_name)
        )
        if skill_id is not None:
            resolved_skill_ids.append(int(skill_id))
    return resolved_skill_ids


def get_all_skills() -> list[dict[str, str]]:
    """
    :return: [{'name': '冰锋横扫', 'url': '/rocom/冰锋横扫'}, ...]
    """
    skills_home_url = f"{BASE_URL}/rocom/%E6%8A%80%E8%83%BD%E5%9B%BE%E9%89%B4"
    skills: list[dict[str, str]] = []
    root = _get_html_root(skills_home_url)
    skill_ele_arr = root.xpath(
        '//*[@id="CardSelectTr"]//div[@class="rocom_skill_bg new_page_link"]'
    )
    for skill_ele in skill_ele_arr:
        skill_name = _first_text(skill_ele, "./p/a//text()")
        skill_url = _first_text(skill_ele, "./p/a/@href")
        if skill_name and skill_url:
            skills.append({"name": skill_name, "url": skill_url})
    return skills


def get_skill_detail(skill_url: str) -> dict[str, Any]:
    """
    :param skill_url: /rocom/冰锋横扫
    :return: {
        'name': '冰锋横扫',
        'attribute': '冰系',
        'cost': 4,
        'category': '魔攻',
        'power': 0,
        'description': '造成魔伤...'
    }
    """
    root = _get_html_root(skill_url)
    skill = root.xpath(
        '//div[@class="rocom_skill_template_box"]/div[@class="rocom_skill_template_rightBox"]'
    )[0]
    skill_power_text = _normalize_text_list(
        skill.xpath('.//div[@class="rocom_skill_template_skillPower"]//text()')
    )
    skill_effect_text = "".join(
        _normalize_text_list(
            skill.xpath('.//div[@class="rocom_skill_template_skillEffect"]//text()')
        )
    )
    return {
        "name": _first_text(
            skill, './div[@class="rocom_skill_template_skillName"]/text()'
        ),
        "attribute": _first_text(
            skill, './/div[@class="rocom_skill_template_skillAttribute"]//text()'
        ),
        "cost": _parse_int(
            _first_text(
                skill, './/div[@class="rocom_skill_template_skillConsume"]//text()[2]'
            )
        ),
        "category": _first_text(
            skill, './/div[@class="rocom_skill_template_skillSort"]//text()'
        ),
        "power": _parse_int(skill_power_text[-1] if skill_power_text else ""),
        "description": skill_effect_text,
    }


def get_all_rocom() -> list[str]:
    """
    :return: ['/rocom/迪莫', ...]
    """
    rocom_home_url = f"{BASE_URL}/rocom/%E7%B2%BE%E7%81%B5%E5%9B%BE%E9%89%B4"
    root = _get_html_root(rocom_home_url)
    rocom_urls: list[str] = []
    rocom_ele_arr = root.xpath('//div[@id="CardSelectTr"]/div')
    for rocom_ele in rocom_ele_arr:
        url = _first_text(rocom_ele, ".//a/@href")
        if url:
            rocom_urls.append(url)
    return rocom_urls


def get_rocom_details(
    rocom_url: str,
    skill_name_to_id: dict[str, int] | Callable[[str], int | None] | None = None,
) -> dict[str, Any]:
    """
    抓取单个精灵详情并返回与 Pet 模型对齐的数据字典。

    :param rocom_url: 精灵详情页地址，可传完整 URL 或 `/rocom/迪莫` 这种相对路径
    :param skill_name_to_id: 技能名到技能 ID 的映射；若提供则把技能列表解析为 ID
    :return: 与 Pet 模型字段对齐的字典
    """
    root = _get_html_root(rocom_url)

    name_line = _first_text(
        root, '//div[contains(@class, "rocom_sprite_grament_name")]//p/text()'
    )
    id_match = re.search(r"NO\s*0*(\d+)\.(.+)", name_line)
    if not id_match:
        raise ValueError(f"无法从页面中解析精灵编号和名称: {name_line!r}")

    stat_name_to_field = {
        "生命": "hp",
        "物攻": "attack",
        "魔攻": "magic_attack",
        "物防": "defense",
        "魔防": "magic_defense",
        "速度": "speed",
    }
    stats: dict[str, int] = {field: 0 for field in stat_name_to_field.values()}
    qualification_items = root.xpath(
        '//div[contains(@class, "rocom_sprite_info_qualification")]/li'
    )
    for item in qualification_items:
        stat_name = _first_text(item, './/p[contains(@class, "qualification_name")]/text()')
        stat_value = _parse_int(
            _first_text(item, './/p[contains(@class, "qualification_value")]/text()')
        )
        field_name = stat_name_to_field.get(stat_name)
        if field_name:
            stats[field_name] = stat_value

    primary_attrs = _normalize_text_list(
        root.xpath(
            '//div[contains(@class, "rocom_sprite_grament_attributes_text")]//p/text()'
        )
    )
    innate_skill_names = _extract_skill_names(root, "精灵技能")
    bloodline_skill_names = _extract_skill_names(root, "血脉技能")
    extended_skill_names = _extract_skill_names(root, "可学技能石")

    innate_skill_ids = _resolve_skill_ids(innate_skill_names, skill_name_to_id)
    bloodline_skill_ids = _resolve_skill_ids(bloodline_skill_names, skill_name_to_id)
    extended_skill_ids = _resolve_skill_ids(extended_skill_names, skill_name_to_id)

    return {
        "id": int(id_match.group(1)),
        "name": id_match.group(2).strip(),
        "primary_attrs": orjson.dumps(primary_attrs).decode("utf-8"),
        "race_total": _parse_int(
            _first_text(
                root,
                '//div[contains(@class, "rocom_sprite_info_title")]/p[last()]/text()',
            )
        ),
        "hp": stats["hp"],
        "attack": stats["attack"],
        "magic_attack": stats["magic_attack"],
        "defense": stats["defense"],
        "magic_defense": stats["magic_defense"],
        "speed": stats["speed"],
        "trait": _first_text(
            root,
            '//p[contains(@class, "rocom_sprite_info_characteristic_text")]/text()',
        ),
        "innate_skills": orjson.dumps(
            innate_skill_ids if skill_name_to_id else innate_skill_names
        ).decode("utf-8"),
        "bloodline_skill": orjson.dumps(
            bloodline_skill_ids if skill_name_to_id else bloodline_skill_names
        ).decode("utf-8"),
        "extended_skills": orjson.dumps(
            extended_skill_ids if skill_name_to_id else extended_skill_names
        ).decode("utf-8"),
    }


if __name__ == "__main__":
    logger.info(get_rocom_details("/rocom/%E9%9B%AA%E8%B1%86%E4%B8%81"))
