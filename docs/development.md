# 开发文档

## 1. 项目概述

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
├── pyproject.toml           # uv 项目配置与依赖
├── scrapy.cfg               # Scrapy 项目配置
├── crawler/                 # Scrapy 爬虫包
│   ├── spiders/             # 爬虫: pet_spider.py, skill_spider.py
│   ├── items.py             # Scrapy Item 定义
│   ├── pipelines.py         # 数据清洗与入库管道
│   ├── middlewares.py       # 请求/响应中间件
│   └── settings.py          # Scrapy 配置 (含 GAME_VERSION)
├── models/                  # SQLAlchemy ORM 模型（爬虫与 API 共享）
│   ├── pet.py               # Pet 模型
│   └── skill.py             # Skill 模型
├── db/                      # 数据库引擎与 CRUD
│   ├── engine.py            # 引擎、会话管理
│   └── crud.py              # CRUD 封装
├── api/                     # FastAPI 路由
├── app.py                   # FastAPI 入口
├── ui.py                    # Streamlit 界面
├── database/                # 数据文件目录（gitignored，通过 Release 发布）
│   └── roco_v{版本号}.db    # 版本化 SQLite 文件
└── docs/                    # 文档
```

> 根目录即 uv Python 项目，爬虫与 Web 服务共享同一套 ORM 模型和数据库连接。爬虫可由 API 接口触发调度，也可直接通过 scrapy 命令运行。`database/` 目录已加入 .gitignore，数据库文件通过 GitHub Release 单独分发。

## 2. 环境搭建

### 2.1 基础依赖

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) 包管理器
- Git

### 2.2 安装步骤

```bash
# 克隆项目
git clone <repo-url>
cd RocoDB

# 使用 uv 安装依赖
uv sync
```

### 2.3 核心依赖

| 包名       | 用途                 |
| ---------- | -------------------- |
| scrapy     | 爬虫框架             |
| sqlalchemy | 数据库 ORM           |
| pydantic   | 数据校验             |
| loguru     | 日志系统             |
| tqdm       | 进度条               |
| polars     | 数据处理             |
| orjson     | 高性能 JSON 序列化   |
| fastapi    | Web API 框架         |
| uvicorn    | ASGI 服务器          |
| streamlit  | Web 可视化界面       |
| ruff       | 代码格式化与静态检查 |

## 3. 模块说明

### 3.1 crawler/ - 爬虫模块

负责从 Bilibili Wiki 采集数据，直接复用根包中的 `models/` 和 `db/` 模块。

#### 3.1.1 Spider

- **skill_spider.py**: 技能数据爬虫，采集所有技能的基本信息
- **pet_spider.py**: 精灵数据爬虫，采集精灵图鉴信息

> **采集顺序要求**: 必须先运行 skill_spider，再运行 pet_spider，因为精灵表的技能字段引用技能表 ID。

#### 3.1.2 Items

在 `crawler/items.py` 中定义 Scrapy Item：

- `PetItem`: 精灵数据项
- `SkillItem`: 技能数据项

#### 3.1.3 Pipelines

在 `crawler/pipelines.py` 中实现数据处理逻辑：

1. 数据清洗：去除 HTML 标签、修正格式、类型转换
2. 数据校验：使用 Pydantic 验证数据完整性
3. 数据入库：通过 `db/crud.py` 写入 SQLite

#### 3.1.4 Settings

`crawler/settings.py` 中的关键配置：

- `GAME_VERSION`: 游戏版本号，决定数据库文件名
- `DOWNLOAD_DELAY`: 下载延迟，避免对数据源施压
- `ROBOTSTXT_OBEY`: 遵守 robots.txt
- `ITEM_PIPELINES`: 启用的 Pipeline 配置

### 3.2 models/ - ORM 模型

定义 SQLAlchemy ORM 模型，供爬虫和 Web API 共享使用。

**Pet 模型** (`models/pet.py`):
```python
class Pet(Base):
    __tablename__ = "pets"
    id: Mapped[int]              # 官方编号，主键非自增
    name: Mapped[str]            # 精灵名称
    primary_attrs: Mapped[str]   # 主属性 JSON
    race_total: Mapped[int]      # 种族值总和
    hp: Mapped[int]              # 生命
    attack: Mapped[int]          # 物攻
    magic_attack: Mapped[int]    # 魔攻
    defense: Mapped[int]         # 物防
    magic_defense: Mapped[int]   # 魔防
    speed: Mapped[int]           # 速度
    trait: Mapped[str]           # 特性
    innate_skills: Mapped[str]   # 固有技能 JSON
    bloodline_skill: Mapped[str] # 可学习血脉技能 JSON
    extended_skills: Mapped[str] # 拓展技能 JSON
```

**Skill 模型** (`models/skill.py`):
```python
class Skill(Base):
    __tablename__ = "skills"
    id: Mapped[int]              # 自增主键
    name: Mapped[str]            # 技能名称
    attribute: Mapped[str]       # 属性
    power: Mapped[int]           # 威力
    cost: Mapped[int]            # 能耗
    category: Mapped[str]        # 类别
    description: Mapped[str]     # 描述
```

### 3.3 db/ - 数据库引擎与 CRUD

管理数据库引擎和会话，提供支持版本化数据库文件的 CRUD 封装。

- **engine.py**: 根据 `GAME_VERSION` 构建数据库路径 `database/roco_v{版本号}.db`，创建 Engine 与 Session，自动建表
- **crud.py**: 封装技能和精灵的增删改查操作

### 3.4 api/ & app.py - Web API（第二阶段）

提供 RESTful API：

- `GET /pets` / `GET /pets/{id}` - 精灵查询（支持分页、筛选）
- `GET /skills` / `GET /skills/{id}` - 技能查询
- `PUT /pets/{id}` / `PUT /skills/{id}` - 数据更新
- `POST /crawl/{spider}` - 触发爬虫采集任务

### 3.5 ui.py - Streamlit 界面（第二阶段）

提供可视化界面：数据库版本选择、精灵图鉴浏览与搜索、技能库浏览、数据编辑。

## 4. 数据流

```
Bilibili Wiki ──> Scrapy Spider ──> Pipeline (清洗/校验) ──> SQLite DB
                                                                │
                                    Streamlit UI <── FastAPI <──┘
```

## 5. 数据版本管理

- 数据库文件命名: `roco_v{GAME_VERSION}.db`
- 版本号在运行爬虫时通过 `-s GAME_VERSION=x.x.x` 指定
- 不同版本的数据库互相独立，不做增量更新
- `database/` 目录存放所有版本的数据库文件，已加入 .gitignore，通过 GitHub Release 单独分发

## 6. 运行指南

### 6.1 运行爬虫

```bash
# 第一步：采集技能数据
uv run scrapy crawl skills -s GAME_VERSION=1.0.0

# 第二步：采集精灵数据
uv run scrapy crawl pets -s GAME_VERSION=1.0.0
```

### 6.2 启动 Web 服务

```bash
# 启动 API 服务 (开发模式)
uv run uvicorn app:app --reload --port 8000

# 启动 Streamlit 界面
uv run streamlit run ui.py --server.port 8501
```

### 6.3 代码检查

```bash
# 格式化代码
uv run black .

# 静态检查
uv run ruff check .

# 自动修复
uv run ruff check --fix .
```
