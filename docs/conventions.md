# 开发规范

## 1. Python 编码规范

### 1.1 基本风格

- 遵循 **PEP 8** 编码风格
- 使用 **black** 进行代码格式化，使用 **ruff** 进行静态检查
- 行宽上限: 120 字符
- 缩进: 4 空格

### 1.2 类型注解

所有函数签名必须包含完整的类型标注：

```python
# ✅ 正确
def get_pet_by_id(session: Session, pet_id: int) -> Pet | None:
    ...

# ❌ 错误
def get_pet_by_id(session, pet_id):
    ...
```

### 1.3 日志规范

- 统一使用 **loguru** 进行日志输出
- **禁止**使用 `print()` 进行任何输出
- 日志级别使用规范：
  - `logger.debug()` - 调试信息
  - `logger.info()` - 正常流程信息
  - `logger.warning()` - 警告信息
  - `logger.error()` - 错误信息

```python
from loguru import logger

# ✅ 正确
logger.info("采集精灵数据: id={}", pet_id)

# ❌ 错误
print(f"采集精灵数据: id={pet_id}")
```

### 1.4 JSON 处理

- 使用 **orjson** 替代标准库 json
- orjson 提供更好的性能和对 Python 类型的支持

```python
import orjson

data = orjson.dumps({"key": "value"})
parsed = orjson.loads(data)
```

### 1.5 数据校验

- 使用 **Pydantic BaseModel** 进行数据校验
- 数据从外部进入系统时（爬虫采集、API 输入）必须经过 Pydantic 校验

```python
from pydantic import BaseModel

class PetData(BaseModel):
    id: int
    name: str
    primary_attrs: list[str]
    ...
```

## 2. 命名约定

| 对象        | 命名风格         | 示例               |
| ----------- | ---------------- | ------------------ |
| 模块/文件名 | snake_case       | `pet_spider.py`    |
| 类名        | PascalCase       | `PetSpider`, `Pet` |
| 函数/方法   | snake_case       | `get_pet_by_id()`  |
| 变量        | snake_case       | `pet_name`         |
| 常量        | UPPER_SNAKE_CASE | `GAME_VERSION`     |
| ORM 模型类  | 单数 PascalCase  | `Pet`, `Skill`     |
| 数据库表名  | 复数 snake_case  | `pets`, `skills`   |

## 3. 项目结构规范

### 3.1 模块职责分离

- **crawler/**: 仅包含爬虫相关逻辑（采集、清洗）
- **database/**: 仅包含数据库相关逻辑（模型、连接、CRUD）
- **server/**: 仅包含 Web 服务逻辑（API、UI）
- **docs/**: 仅包含项目文档

### 3.2 导入规范

导入顺序按以下分组，组间空一行：

1. 标准库
2. 第三方库
3. 项目内部模块

```python
import json
from pathlib import Path

from loguru import logger
from scrapy import Spider
from sqlalchemy.orm import Session

from database.models import Pet, Skill
from database.crud import create_pet
```

## 4. 爬虫开发规范

### 4.1 Spider 规范

- 每个数据源对应一个独立的 Spider
- 使用 `name` 属性命名 Spider，采用复数形式（如 `pets`, `skills`）
- Spider 只负责解析页面结构，提取原始数据
- 数据清洗和转换在 Pipeline 中完成

### 4.2 请求规范

- 设置合理的 `DOWNLOAD_DELAY`（≥ 1 秒）
- `ROBOTSTXT_OBEY = True`
- 设置 User-Agent 标识
- 使用 `CONCURRENT_REQUESTS` 控制并发数（建议 ≤ 4）

### 4.3 Pipeline 规范

- 数据清洗 Pipeline 在前，入库 Pipeline 在后
- Pipeline 应具有幂等性，重复运行不产生重复数据
- 异常数据记录日志并跳过，不中断采集流程

## 5. 数据库开发规范

### 5.1 ORM 模型

- 所有模型定义集中在 `database/models.py`
- 使用 SQLAlchemy 2.0+ 的 Mapped 注解风格
- Pet 的 `id` 字段为官方编号，不使用自增
- Skill 的 `id` 使用自增主键

### 5.2 数据库操作

- 所有数据库操作通过 `database/crud.py` 封装
- 禁止在爬虫或 Web 层直接操作 Session
- 批量写入使用 `session.add_all()` 配合事务

### 5.3 版本化管理

- 数据库文件格式: `roco_v{版本号}.db`
- 版本号格式: 语义化版本（如 `1.0.0`）
- 数据库文件存放在 `database/data/` 目录

## 6. Web 服务开发规范（第二阶段）

### 6.1 API 规范

- 遵循 RESTful 设计原则
- 使用 Pydantic 定义请求/响应模型
- 统一错误响应格式
- 添加适当的 API 文档注释

### 6.2 Streamlit 规范

- 页面布局清晰，组件合理分组
- 使用 `st.cache_data` 缓存数据库查询结果
- 操作反馈使用 `st.success` / `st.error` / `st.warning`

## 7. Git 提交规范

### 7.1 Commit Message 格式

```
<type>(<scope>): <subject>
```

**type 类型**:

| 类型     | 说明                   |
| -------- | ---------------------- |
| feat     | 新功能                 |
| fix      | 修复 Bug               |
| docs     | 文档变更               |
| style    | 代码格式（不影响逻辑） |
| refactor | 代码重构               |
| perf     | 性能优化               |
| test     | 测试相关               |
| chore    | 构建/工具变更          |

**scope**: `crawler`, `database`, `server`, `docs`

**示例**:

```
feat(crawler): 实现技能数据爬虫
fix(database): 修复 JSON 字段序列化问题
docs: 更新开发文档
chore: 添加 ruff 配置
```

### 7.2 分支管理

- `main`: 主分支，保持稳定
- `dev`: 开发分支
- `feat/*`: 功能分支
- `fix/*`: 修复分支
