# RocoDB

[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://www.python.org/)
[![Scrapy](https://img.shields.io/badge/Scrapy-2.x-green.svg)](https://scrapy.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-latest-009688.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Data: CC BY-NC-SA 4.0](https://img.shields.io/badge/Data-CC%20BY--NC--SA%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by-nc-sa/4.0/)

洛克王国游戏数据采集与管理工具，从 [Bilibili Wiki](https://wiki.biligame.com/rocom/) 采集精灵图鉴、技能数据等信息，存储至 SQLite 数据库，并提供 Web 界面进行数据查阅与管理。


## 项目结构

```
RocoDB/
├── AGENTS.md              # AI 辅助开发指南
├── README.md              # 项目说明
├── pyproject.toml         # uv 项目配置与依赖
├── scrapy.cfg             # Scrapy 项目配置
├── crawler/               # Scrapy 爬虫包
│   ├── spiders/             # 爬虫定义
│   │   ├── pet_spider.py    # 精灵数据爬虫
│   │   └── skill_spider.py  # 技能数据爬虫
│   ├── items.py             # 数据模型定义
│   ├── pipelines.py         # 数据处理管道
│   ├── middlewares.py       # 中间件
│   └── settings.py          # Scrapy 配置
├── models/                # SQLAlchemy ORM 模型（爬虫与 API 共享）
│   ├── pet.py               # Pet 模型
│   └── skill.py             # Skill 模型
├── db/                    # 数据库引擎与 CRUD
│   ├── engine.py            # 数据库引擎与会话
│   └── crud.py              # 数据库 CRUD 操作
├── api/                   # FastAPI 路由
├── app.py                 # FastAPI 应用入口
├── ui.py                  # Streamlit 界面
├── database/              # 数据文件目录（gitignored）
│   └── roco_v{版本号}.db    # 版本化 SQLite 数据库文件
└── docs/                  # 项目文档
    ├── development.md       # 开发文档
    ├── conventions.md       # 开发规范
    ├── changelog.md         # 修改日志
    └── roadmap.md           # 开发计划
```

## 数据库设计

### 精灵表 (pets)

| 字段            | 类型       | 说明                                 |
| --------------- | ---------- | ------------------------------------ |
| id              | INTEGER PK | 官方编号（非自增）                   |
| name            | TEXT       | 精灵名称                             |
| primary_attrs   | JSON       | 主属性（可多种）                     |
| race_total      | INTEGER    | 种族值总和                           |
| hp              | INTEGER    | 生命                                 |
| attack          | INTEGER    | 物攻                                 |
| magic_attack    | INTEGER    | 魔攻                                 |
| defense         | INTEGER    | 物防                                 |
| magic_defense   | INTEGER    | 魔防                                 |
| speed           | INTEGER    | 速度                                 |
| trait           | TEXT       | 特性描述                             |
| innate_skills   | JSON       | 固有技能（引用技能表 ID）            |
| bloodline_skill | JSON       | 可学习血脉技能（引用技能表 ID 列表） |
| extended_skills | JSON       | 拓展技能（技能石学习）               |

### 技能表 (skills)

| 字段        | 类型       | 说明     |
| ----------- | ---------- | -------- |
| id          | INTEGER PK | 自增主键 |
| name        | TEXT       | 技能名称 |
| attribute   | TEXT       | 技能属性 |
| power       | INTEGER    | 威力     |
| cost        | INTEGER    | 能耗     |
| category    | TEXT       | 类别     |
| description | TEXT       | 描述     |

## 快速开始

### 环境要求

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) 包管理器

### 安装

```bash
# 克隆项目
git clone <repo-url>
cd RocoDB

# 安装依赖
uv sync
```

### 获取数据库

从 [GitHub Releases](https://github.com/<repo>/releases) 下载 `roco_v{version}.db` 放入 `database/` 目录。

### 运行爬虫

```bash
# 指定游戏版本进行数据采集
uv run scrapy crawl skills -s GAME_VERSION=1.0.0
uv run scrapy crawl pets -s GAME_VERSION=1.0.0
```

### 启动 Web 服务（第二阶段）

```bash
# 启动 FastAPI 服务
uv run uvicorn app:app --reload

# 启动 Streamlit 界面
uv run streamlit run ui.py
```

## 技术栈

| 分类     | 技术                      |
| -------- | ------------------------- |
| 语言     | Python 3.12+              |
| 包管理   | uv                        |
| 爬虫框架 | Scrapy                    |
| Web 框架 | FastAPI                   |
| 前端界面 | Streamlit                 |
| 数据库   | SQLite + SQLAlchemy (ORM) |
| 数据处理 | Polars, Pydantic          |
| 序列化   | orjson                    |
| 日志     | Loguru                    |
| 进度条   | tqdm                      |

## 数据来源

数据来源于 [Bilibili Wiki - 洛克王国](https://wiki.biligame.com/rocom/)，采集数据遵循 **CC BY-NC-SA 4.0** 协议。

## 许可证

- **项目代码**: [MIT License](https://opensource.org/licenses/MIT)
- **采集数据**: [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)（数据来源要求，不可用于商业用途）
