# AGENTS.md - RocoDB AI 辅助开发指南

## 项目概述

RocoDB 是洛克王国游戏数据采集与管理系统。从 Bilibili Wiki (https://wiki.biligame.com/rocom/) 采集精灵图鉴和技能数据，存储至版本化 SQLite 数据库，并提供 FastAPI + Streamlit Web 界面进行数据管理。

## 技术栈

- **语言**: Python 3.12+
- **包管理**: uv
- **爬虫**: Scrapy
- **数据库**: SQLite + SQLAlchemy ORM
- **Web**: FastAPI (API) + Streamlit (UI)
- **工具库**: loguru (日志), tqdm (进度), pydantic (数据校验), polars (数据处理), orjson (序列化)

## 项目结构

```
RocoDB/
├── crawler/           # Scrapy 爬虫模块
│   ├── spiders/       # 爬虫: pet_spider.py, skill_spider.py
│   ├── items.py       # Scrapy Item 定义
│   ├── pipelines.py   # 数据清洗与入库管道
│   ├── middlewares.py  # 请求/响应中间件
│   └── settings.py    # Scrapy 配置 (含 GAME_VERSION)
├── database/          # 数据库模块
│   ├── models.py      # SQLAlchemy ORM 模型
│   ├── engine.py      # 数据库引擎、会话管理
│   ├── crud.py        # CRUD 封装
│   └── data/          # 版本化 .db 文件: roco_v{版本}.db
├── server/            # Web 服务 (第二阶段)
│   ├── api/           # FastAPI 路由
│   ├── app.py         # FastAPI 入口
│   └── ui.py          # Streamlit 界面
└── docs/              # 文档
```

## 数据库设计

两张核心表：

### pets (精灵表)
- `id` INTEGER PK - 官方编号，非自增
- `name` TEXT - 精灵名称
- `primary_attrs` JSON - 主属性（可多值）
- `race_total` INTEGER - 种族值总和
- `hp`, `attack`, `magic_attack`, `defense`, `magic_defense`, `speed` INTEGER - 六维数值
- `trait` TEXT - 特性描述
- `innate_skills` JSON - 固有技能 ID 列表
- `bloodline_skill` JSON - 可学习血脉技能 ID 列表
- `extended_skills` JSON - 拓展技能 ID 列表

### skills (技能表)
- `id` INTEGER PK AUTOINCREMENT
- `name` TEXT - 技能名称
- `attribute` TEXT - 属性
- `power` INTEGER - 威力
- `cost` INTEGER - 能耗
- `category` TEXT - 类别
- `description` TEXT - 描述

## 编码规范

### Python 风格
- 遵循 PEP 8，使用 black 格式化，ruff lint
- 类型注解：所有函数签名必须带类型标注
- 使用 Pydantic BaseModel 做数据校验
- 日志统一使用 loguru，禁止 print 输出
- JSON 序列化使用 orjson

### 命名约定
- 模块/文件名: snake_case
- 类名: PascalCase
- 函数/变量: snake_case
- 常量: UPPER_SNAKE_CASE
- SQLAlchemy 模型类名单数 (Pet, Skill), 表名复数 (pets, skills)

### 爬虫规范
- 每个数据源对应一个 Spider
- 遵守 robots.txt 和合理的请求间隔
- 数据清洗在 Pipeline 中完成
- 采集逻辑与存储逻辑分离

### 数据库规范
- 数据库文件按版本号命名: `roco_v{版本号}.db`
- 版本号通过 Scrapy settings 的 `GAME_VERSION` 指定
- ORM 模型集中定义在 `database/models.py`
- 所有数据库操作通过 `database/crud.py` 封装

## 常用命令

```bash
# 安装依赖
uv sync

# 运行爬虫 (需指定版本)
uv run scrapy crawl pets -s GAME_VERSION=1.0.0
uv run scrapy crawl skills -s GAME_VERSION=1.0.0

# 启动 API 服务
uv run uvicorn server.app:app --reload

# 启动 Streamlit
uv run streamlit run server/ui.py

# 代码格式化与检查
uv run black .
uv run ruff check .
```

## 开发注意事项

1. **数据版本化**: 数据库与游戏版本绑定，运行爬虫前必须指定 `GAME_VERSION`
2. **许可证**: 项目代码采用 MIT 开源，采集数据遵循 CC BY-NC-SA 4.0，不可用于商业用途
3. **增量设计**: 表结构未来可能扩展，ORM 模型需保留扩展性
4. **技能先行**: 采集时应先采集技能表，再采集精灵表（精灵表引用技能 ID）
5. **请求礼貌**: 爬虫需设置合理的下载延迟，避免对数据源造成压力
6. **血脉规则**: 血脉属性属于玩家可变更配置，不作为默认静态数据采集；仅采集精灵可学习的血脉技能列表
