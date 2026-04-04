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
- **models/**: 仅包含 ORM 模型定义
- **db/**: 仅包含数据库引擎与 CRUD 封装
- **api/**: 仅包含 FastAPI 路由
- **database/**: 版本化数据库文件存放目录（非 Python 模块）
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

from models.pet import Pet
from models.skill import Skill
from db.crud import create_pet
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

- 模型定义位于 `models/`，每张表对应一个文件
- 使用 SQLAlchemy 2.0+ 的 Mapped 注解风格
- Pet 的 `id` 字段为官方编号，不使用自增
- Skill 的 `id` 使用自增主键

### 5.2 数据库操作

- 所有数据库操作通过 `db/crud.py` 封装
- 禁止在爬虫或 Web 层直接操作 Session
- 批量写入使用 `session.add_all()` 配合事务

### 5.3 版本化管理

- 数据库文件格式: `roco_v{版本号}.db`
- 版本号格式: 语义化版本（如 `1.0.0`）
- 数据库文件存放在 `database/` 目录，已加入 .gitignore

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

---

## 8. 设计哲学

### 三条铁律

1. **每行代码必须有存在理由** — 不为“将来可能”写代码
2. **一个模块只做一件事** — 并把它做好
3. **改一个功能不需要理解整个系统**

---

### 写之前先问（五问检查）

| 问题                           | 不通过则 |
| ------------------------------ | -------- |
| 解决的是当前已确认的需求吗？   | 不写     |
| 有现成模块可复用吗？           | 复用     |
| 抽象层被 2+ 实际场景驱动了吗？ | 不抽象   |
| 删掉后功能会受影响吗？         | 删掉     |
| 新人 30 秒内能理解意图吗？     | 重构     |

---

### 分层架构

```
Interface 层  → 参数校验、协议转换、响应封装
Service 层    → 业务规则、流程控制、事务管理
Domain 层     → 实体、值对象、领域事件
Infra 层      → 数据库、缓存、外部 API
```

**跨层规则：** 依赖只能从上往下；层间通过接口通信；每层用自己的数据结构（DTO/BO/Entity/PO）。

---

### 函数设计

- **单一职责**：需要用“和”描述就该拆分
- **参数**：0-2 理想，3 可接受，≥4 必须封装为对象
- **长度**：≤ 20 行（不含空行注释），超过则提取子函数
- **单一抽象层级**：函数内所有操作在同一层级

---

### 注释哲学

代码说“怎么做”，注释说“为什么”。

```python
# ✅ 支付网关限制，金额必须以分为单位
amount_in_cents = round(amount * 100)

# ❌ 获取精灵列表  ← 废话
pets = get_pet_list()
```

---

### 防过度设计红线

| 模式        | 禁止                       | 允许                      |
| ----------- | -------------------------- | ------------------------- |
| 接口/抽象类 | 只有1 个实现               | 2+ 实现且需运行时切换     |
| 泛型        | 只有1 种类型使用           | 多类型且逻辑一致          |
| 事件系统    | 只有1 个监听者             | 多对多通信需解耦          |
| 配置化      | 不会变的值                 | 需免改代码调整的值        |
| 微服务      | 团队 < 20 人无独立部署需求 | 有明确独立部署/扩缩容需求 |

**YAGNI 判断：**
- 当前需求要求 → ✅ 实现
- 以后加成本 ≈ 现在加 → ❌ 不写
- 以后加成本 >> 现在加 → 🤔 仅预留接口，不写实现

---

### 内聚与耦合

**内聚检查：** 遮住类名，只看方法列表，能猜出职责吗？

```python
# ✅
class PetPriceCalculator:
    calculate_base_price, apply_discount, calculate_final_price

# ❌
class PetService:
    calculate_price, send_email, export_pdf, validate_address
```

**耦合检查：** 替换模块 A 的实现，需改几个文件？

```python
# ✅ 依赖抽象接口，替换实现零改动
class PetRepository(Protocol): ...
class SqlitePetRepository(PetRepository): ...

# ❌ 直接依赖具体实现
def get_pet(id: int):
    with engine.connect() as conn:  # 换就要改每一处
        ...
```

---

### 错误处理四原则

1. **快速失败** — 函数入口校验，不等深层才报错
2. **有意义的错误类型** — 自定义异常表达具体失败原因
3. **只在能处理的地方捕获** — 能恢复则处理；需转换则包装重抛；不知怎办则不 catch
4. **日志带上下文** — `logger.error('采集失败', spider=spider_name, url=url, error=e)`

---

### 代码生成约束

**生成策略：**
- **最小可用** — 先跑通核心流程，再迭代，不要一次性生成“企业级架构”
- **渐进复杂度** — 1 个实现不建接口，1 种策略不用模式，1 个观察者不用事件
- **显式优于隐式** — 少用装饰器魔法、元编程、运行时代理

**输出格式：**
1. **方案说明**（2-3 句）— 为什么这样设计
2. **核心代码** — 只含关键实现，不生成样板
3. **扩展指引** — 未来怎么改（而非现在实现）
4. **不做清单** — 故意不做什么，以及为什么
