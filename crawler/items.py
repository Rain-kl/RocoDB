import scrapy


class SkillItem(scrapy.Item):
    name = scrapy.Field()
    attribute = scrapy.Field()
    power = scrapy.Field()
    cost = scrapy.Field()
    category = scrapy.Field()
    description = scrapy.Field()


class PetItem(scrapy.Item):
    is_boss = scrapy.Field()
    id = scrapy.Field()
    name = scrapy.Field()
    primary_attrs = scrapy.Field()
    race_total = scrapy.Field()
    hp = scrapy.Field()
    attack = scrapy.Field()
    magic_attack = scrapy.Field()
    defense = scrapy.Field()
    magic_defense = scrapy.Field()
    speed = scrapy.Field()
    trait = scrapy.Field()
    innate_skills = scrapy.Field()
    bloodline_skill = scrapy.Field()
    extended_skills = scrapy.Field()
    evolution_chain = scrapy.Field()
    is_final_form = scrapy.Field()
