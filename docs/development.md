# 开发文档

## 1. 概述

RocoDB 是一个面向洛克王国游戏的数据采集与管理系统，分为两个主要阶段：数据采集和数据管理。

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

### 3.1 crawler - 爬虫模块

负责从 Bilibili Wiki 采集数据。

#### 3.1.1 Spider

- **skill_spider.py**: 技能数据爬虫，采集所有技能的基本信息
- **pet_spider.py**: 精灵数据爬虫，采集精灵图鉴信息

> **采集顺序要求**: 必须先运行 skill_spider 采集技能数据，再运行 pet_spider 采集精灵数据，因为精灵表中的技能字段引用了技能表的 ID。

#### 3.1.2 Items

在 `items.py` 中定义 Scrapy Item，对应数据库表结构：

- `PetItem`: 精灵数据项
- `SkillItem`: 技能数据项

#### 3.1.3 Pipelines

在 `pipelines.py` 中实现数据清洗与入库逻辑：

1. 数据清洗：去除 HTML 标签、修正格式、类型转换
2. 数据校验：使用 Pydantic 模型验证数据完整性
3. 数据入库：通过 database 模块写入 SQLite

#### 3.1.4 Settings

`settings.py` 中的关键配置：

- `GAME_VERSION`: 游戏版本号，决定数据库文件名
- `DOWNLOAD_DELAY`: 下载延迟，避免对数据源施压
- `ROBOTSTXT_OBEY`: 遵守 robots.txt
- `ITEM_PIPELINES`: 启用的 Pipeline 配置

### 3.2 database - 数据库模块

负责数据库连接管理和数据持久化。

#### 3.2.1 models.py

使用 SQLAlchemy ORM 定义两张核心表：

**Pet 模型**:
```python
class Pet(Base):
    __tablename__ = "pets"
    id: Mapped[int]              # 官方编号，主键非自增
    name: Mapped[str]            # 精灵名称
    primary_attrs: Mapped[str]   # 主属性 JSON
    bloodline_attr: Mapped[str]  # 血脉属性
    race_total: Mapped[int]      # 种族值总和
    hp: Mapped[int]              # 生命
    attack: Mapped[int]          # 物攻
    magic_attack: Mapped[int]    # 魔攻
    defense: Mapped[int]         # 物防
    magic_defense: Mapped[int]   # 魔防
    speed: Mapped[int]           # 速度
    trait: Mapped[str]           # 特性
    innate_skills: Mapped[str]   # 固有技能 JSON
    bloodline_skill: Mapped[int] # 血脉技能 FK → skills.id
    extended_skills: Mapped[str] # 拓展技能 JSON
```

**Skill 模型**:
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

#### 3.2.2 engine.py

数据库引擎管理：

- 根据 `GAME_VERSION` 构建数据库路径: `database/data/roco_v{版本号}.db`
- 创建 SQLAlchemy Engine 和 Session
- 自动建表

#### 3.2.3 crud.py

封装所有数据库增删改查操作：

- 技能 CRUD: 创建、批量写入、按 ID/名称查询
- 精灵 CRUD: 创建、批量写入、按 ID/名称查询、按属性筛选

### 3.3 server - Web 服务模块（第二阶段）

#### 3.3.1 FastAPI (app.py)

提供 RESTful API：

- `GET /pets` - 获取精灵列表（支持分页、筛选）
- `GET /pets/{id}` - 获取精灵详情
- `GET /skills` - 获取技能列表
- `GET /skills/{id}` - 获取技能详情
- `PUT /pets/{id}` - 更新精灵数据
- `PUT /skills/{id}` - 更新技能数据

#### 3.3.2 Streamlit (ui.py)

提供可视化界面：

- 数据库版本选择
- 精灵图鉴浏览与搜索
- 技能库浏览与搜索
- 数据编辑功能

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
- `database/data/` 目录存放所有版本的数据库文件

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
uv run uvicorn server.app:app --reload --port 8000

# 启动 Streamlit 界面
uv run streamlit run server/ui.py --server.port 8501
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
