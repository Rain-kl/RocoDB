# 开发计划

## 阶段一：数据采集

### M1 - 项目初始化

- [x] 创建项目结构
- [x] 编写项目文档（README, AGENTS.md, 开发文档, 开发规范, 修改日志, 开发计划）
- [ ] 在根目录初始化 uv 项目，配置 pyproject.toml
- [ ] 安装核心依赖（scrapy, sqlalchemy, fastapi, streamlit 等）
- [ ] 配置 black 格式化与 ruff lint 规则
- [ ] 将 `database/` 加入 .gitignore

### M2 - 数据库模块（models/ & db/）

- [ ] 定义 SQLAlchemy ORM 模型（`models/pet.py`, `models/skill.py`）
- [ ] 实现数据库引擎管理（`db/engine.py`，支持版本化数据库文件）
- [ ] 实现 CRUD 操作封装（`db/crud.py`）
- [ ] 编写数据库模块单元测试

### M3 - 爬虫模块（crawler/）

- [ ] 将爬虫移至根目录 `crawler/`，配置 Scrapy 项目（scrapy.cfg 、settings.py）
- [ ] 定义 Scrapy Items（PetItem, SkillItem）
- [ ] 实现 SkillSpider（技能数据采集）
- [ ] 实现 PetSpider（精灵数据采集）
- [ ] 实现数据清洗 Pipeline
- [ ] 实现数据入库 Pipeline（复用 `db/crud.py`）
- [ ] 配置 Scrapy Settings（下载延迟、并发控制等）
- [ ] 端到端测试：完整采集流程验证

### M4 - 阶段一收尾

- [ ] 数据完整性校验（采集数据与 Wiki 源对比）
- [ ] 修复采集遗漏或异常数据
- [ ] 更新文档

---

## 阶段二：数据管理

### M5 - FastAPI 后端

- [ ] 完善 FastAPI 应用骨架（`app.py`, `api/`）
- [ ] 实现精灵 API 路由（查询、筛选、分页）
- [ ] 实现技能 API 路由（查询、筛选、分页）
- [ ] 实现数据更新 API
- [ ] 实现爬虫调度 API（触发/停止采集任务）
- [ ] 支持选择数据库版本
- [ ] API 文档与错误处理

### M6 - Streamlit 前端

- [ ] 创建 Streamlit 应用骨架
- [ ] 实现数据库版本选择器
- [ ] 实现精灵图鉴浏览页面（列表、搜索、筛选）
- [ ] 实现精灵详情页面
- [ ] 实现技能库浏览页面
- [ ] 实现数据编辑功能

### M7 - 阶段二收尾

- [ ] 界面优化与体验打磨
- [ ] 整体测试
- [ ] 更新文档，编写用户指南

---

## 后续规划

- [ ] 支持更多数据表（如道具表、场景表等）
- [ ] 数据对比功能（跨版本数据差异对比）
- [ ] 数据导出（CSV / Excel）
- [ ] 采集调度自动化
