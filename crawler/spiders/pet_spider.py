from __future__ import annotations

import re

import scrapy
from loguru import logger

from crawler.items import PetItem
from crawler.pipelines import dumps_json
from database.engine import get_session
from database.pet_boss_dao import PetBossDAO
from database.pet_dao import PetDAO
from database.skill_dao import SkillDAO


class PetSpider(scrapy.Spider):
    name = "pets"
    allowed_domains = ["wiki.biligame.com"]
    start_urls = ["https://wiki.biligame.com/rocom/%E7%B2%BE%E7%81%B5%E5%9B%BE%E9%89%B4"]

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._logged_first_detail = False
        self.missing_skill_names: set[str] = set()
        self.crawl_mode = "full"
        self.existing_pet_names: set[str] = set()
        self.existing_boss_pet_names: set[str] = set()

    async def start(self):
        self.skill_name_to_id: dict[str, int] = {}
        game_version = self.settings.get("GAME_VERSION", "0.1.0")
        with get_session(game_version, must_exist=False) as session:
            skill_dao = SkillDAO(session)
            self.skill_name_to_id = skill_dao.get_name_to_id_map()
            self.crawl_mode = self.settings.get("PET_CRAWL_MODE", "full").lower()
            if self.crawl_mode == "incremental":
                self.existing_pet_names = PetDAO(session).get_existing_names()
                self.existing_boss_pet_names = PetBossDAO(session).get_existing_names()
        if not self.skill_name_to_id:
            logger.warning("技能表为空，精灵技能字段将以空列表写入")
        if self.crawl_mode == "incremental":
            logger.info(
                "精灵爬虫运行模式: 增量更新，原始精灵已存在 {} 个，首领精灵已存在 {} 个",
                len(self.existing_pet_names),
                len(self.existing_boss_pet_names),
            )
        else:
            logger.info("精灵爬虫运行模式: 全量更新")
        async for request in super().start():
            yield request

    def parse(self, response: scrapy.http.Response):
        original_entries = self._extract_pet_entries(
            response,
            '//div[@class="rocom_select_original"]/div[@id="CardSelectTr"]/div',
        )
        boss_entries = self._extract_pet_entries(
            response,
            '//div[@class="rocom_select_boss"]/div[@id="CardSelectTr"]/div',
        )

        logger.info("精灵列表抓取完成，原始精灵 {} 条，首领精灵 {} 条", len(original_entries), len(boss_entries))
        if not original_entries and not boss_entries:
            logger.warning("精灵列表为空，停止精灵测试爬取")
            return

        original_skipped = 0
        for pet_entry in original_entries:
            if self.crawl_mode == "incremental" and pet_entry["name"] in self.existing_pet_names:
                original_skipped += 1
                continue
            yield response.follow(pet_entry["url"], callback=self.parse_detail, cb_kwargs={"is_boss": False})

        boss_skipped = 0
        for pet_entry in boss_entries:
            if self.crawl_mode == "incremental" and pet_entry["name"] in self.existing_boss_pet_names:
                boss_skipped += 1
                continue
            yield response.follow(pet_entry["url"], callback=self.parse_detail, cb_kwargs={"is_boss": True})

        if self.crawl_mode == "incremental":
            logger.info(
                "精灵增量更新: 原始跳过 {} 条，待抓取 {} 条；首领跳过 {} 条，待抓取 {} 条",
                original_skipped,
                len(original_entries) - original_skipped,
                boss_skipped,
                len(boss_entries) - boss_skipped,
            )

    def parse_detail(self, response: scrapy.http.Response, is_boss: bool = False):
        name_line = self._first_text(
            response.xpath('//div[contains(@class, "rocom_sprite_grament_name")]//p/text()').getall()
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
        for item in response.xpath('//div[contains(@class, "rocom_sprite_info_qualification")]/li'):
            stat_name = self._first_text(item.xpath('.//p[contains(@class, "qualification_name")]/text()').getall())
            stat_value = self._parse_int(
                self._first_text(item.xpath('.//p[contains(@class, "qualification_value")]/text()').getall())
            )
            field_name = stat_name_to_field.get(stat_name)
            if field_name:
                stats[field_name] = stat_value

        primary_attrs = self._extract_primary_attrs(response)
        evolution_chain = self._extract_evolution_chain(response)
        pet_name = id_match.group(2).strip()
        is_final_form = not evolution_chain or evolution_chain[-1] == pet_name
        innate_skill_names = self._extract_skill_names(response, "精灵技能")
        bloodline_skill_names = self._extract_skill_names(response, "血脉技能")
        extended_skill_names = self._extract_skill_names(response, "可学技能石")

        item = PetItem(
            is_boss=is_boss,
            id=int(id_match.group(1)),
            name=pet_name,
            primary_attrs=dumps_json(primary_attrs),
            race_total=self._parse_int(
                self._first_text(
                    response.xpath('//div[contains(@class, "rocom_sprite_info_title")]/p[last()]/text()').getall()
                )
            ),
            hp=stats["hp"],
            attack=stats["attack"],
            magic_attack=stats["magic_attack"],
            defense=stats["defense"],
            magic_defense=stats["magic_defense"],
            speed=stats["speed"],
            trait=self._first_text(
                response.xpath('//p[contains(@class, "rocom_sprite_info_characteristic_text")]/text()').getall()
            ),
            innate_skills=dumps_json(self._resolve_skill_ids(innate_skill_names)),
            bloodline_skill=dumps_json(self._resolve_skill_ids(bloodline_skill_names)),
            extended_skills=dumps_json(self._resolve_skill_ids(extended_skill_names)),
            evolution_chain=dumps_json(evolution_chain),
            is_final_form=is_final_form,
        )
        if not self._logged_first_detail:
            logger.info("第一个精灵详情: {}", dict(item))
            self._logged_first_detail = True
        yield item

    def _extract_pet_entries(self, response: scrapy.http.Response, xpath: str) -> list[dict[str, str]]:
        pet_entries: list[dict[str, str]] = []
        for pet_node in response.xpath(xpath):
            name = self._first_text(pet_node.xpath(".//a/@title").getall())
            url = pet_node.xpath(".//a/@href").get()
            if url:
                pet_entries.append({"name": name or url.rsplit("/", maxsplit=1)[-1], "url": response.urljoin(url)})
        return pet_entries

    def _extract_skill_names(self, response: scrapy.http.Response, tab_title: str) -> list[str]:
        xpath = (
            f'//div[contains(@class, "tabbertab") and @title="{tab_title}"]'
            '//div[contains(@class, "rocom_sprite_skillName")]/text()'
        )
        return self._normalize_text_list(response.xpath(xpath).getall())

    def _extract_primary_attrs(self, response: scrapy.http.Response) -> list[str]:
        raw_attrs = [
            self._normalize_attribute(value)
            for value in self._normalize_text_list(
                response.xpath('//div[contains(@class, "rocom_sprite_grament_attributes_text")]//p/text()').getall()
            )
        ]

        deduped_attrs: list[str] = []
        for attr in raw_attrs:
            if attr not in deduped_attrs:
                deduped_attrs.append(attr)
        return deduped_attrs

    def _extract_evolution_chain(self, response: scrapy.http.Response) -> list[str]:
        evolution_names = self._normalize_text_list(
            response.xpath('//div[contains(@class, "rocom_spirit_evolution_box")]//a/@title').getall()
        )
        deduped_names: list[str] = []
        for name in evolution_names:
            if name not in deduped_names:
                deduped_names.append(name)
        return deduped_names

    def _resolve_skill_ids(self, skill_names: list[str]) -> list[int]:
        resolved_skill_ids: list[int] = []
        for skill_name in skill_names:
            skill_id = self.skill_name_to_id.get(skill_name)
            if skill_id is not None:
                resolved_skill_ids.append(int(skill_id))
            else:
                self.missing_skill_names.add(skill_name)
        return resolved_skill_ids

    def closed(self, reason: str) -> None:
        if self.missing_skill_names:
            sample = sorted(self.missing_skill_names)[:10]
            logger.warning(
                "存在 {} 个未映射到技能表的技能名，示例: {}",
                len(self.missing_skill_names),
                sample,
            )
        logger.info("精灵抓取结束，关闭原因: {}", reason)

    @staticmethod
    def _normalize_text_list(values: list[str]) -> list[str]:
        return [value.strip() for value in values if value and value.strip()]

    @classmethod
    def _first_text(cls, values: list[str]) -> str:
        cleaned = cls._normalize_text_list(values)
        return cleaned[0] if cleaned else ""

    @staticmethod
    def _normalize_attribute(value: str) -> str:
        return value.removesuffix("系")

    @staticmethod
    def _parse_int(value: str, default: int = 0) -> int:
        match = re.search(r"-?\d+", value or "")
        return int(match.group()) if match else default
