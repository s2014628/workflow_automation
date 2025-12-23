# 严格代码模板和验证机制

## 问题分析

生成的代码仍然出现导入错误：
```
ImportError: cannot import name 'OpenAIChatFormatter' from 'agentscope.model'
```

### 根本原因

1. **导入路径错误**：
   - 代码使用了 `from agentscope.model import OpenAIChatModel, OpenAIChatFormatter`
   - 正确的应该是：`from agentscope.model import OpenAIChatModel` 和 `from agentscope.formatter import OpenAIChatFormatter`

2. **缺少严格的代码模板**：
   - 没有明确的代码结构规范
   - 没有规定每个字段的具体要求
   - 导入顺序和格式不统一

3. **验证不够严格**：
   - 没有检查每个必需的导入
   - 没有验证导入路径的正确性
   - 没有检查参数完整性

## 解决方案

### 1. 创建严格代码模板 (`code_template_strict.py`)

创建了一个严格的代码模板文件，明确规定：
- 每个导入的顺序和路径
- 每个参数的要求
- 代码结构规范
- 禁止使用的模式

### 2. 增强自动修复 (`_auto_fix_common_issues`)

添加了导入路径修复：
- 自动修复 `from agentscope.model import OpenAIChatFormatter` 为 `from agentscope.formatter import OpenAIChatFormatter`
- 自动分离混合导入

### 3. 增强验证 (`_validate_config_import`)

添加了严格的验证：
- 检查每个必需的AgentScope导入
- 验证导入路径的正确性（单数vs复数）
- 检查ReActAgent的必需参数
- 验证OpenAIChatFormatter的导入路径

### 4. 更新代码生成提示词

在 `_generate_code_with_model()` 中：
- 引用严格代码模板
- 明确每个导入的要求
- 强调必须严格遵守模板

## 严格代码模板结构

### Section 1: 标准导入
```python
import sys
import os
from pathlib import Path
```

### Section 2: 项目根路径设置
```python
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))
```

### Section 3: Config导入
```python
try:
    from config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, DEFAULT_MODEL
except ImportError:
    # Fallback to environment variables
    ...
```

### Section 4: AgentScope导入（严格规定）
```python
# 每个导入必须单独一行，使用精确路径
from agentscope.agent import ReActAgent
from agentscope.model import OpenAIChatModel
from agentscope.formatter import OpenAIChatFormatter
from agentscope.memory import InMemoryMemory
from agentscope.message import Msg
```

### Section 5: 模型创建
```python
model = OpenAIChatModel(
    model_name=DEFAULT_MODEL,
    api_key=OPENROUTER_API_KEY,
    stream=False,
    client_args={...}
)
```

### Section 6: Agent创建
```python
agent = ReActAgent(
    name="AgentName",
    sys_prompt="...",
    model=model,  # 必需
    formatter=OpenAIChatFormatter(),  # 必需
    memory=InMemoryMemory(),  # 必需
)
```

### Section 7: Main函数
```python
async def main():
    ...
```

### Section 8: 入口点
```python
if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
```

## 严格验证规则

### 导入验证

1. **必需导入检查**：
   - `from agentscope.agent import ReActAgent` ✓
   - `from agentscope.model import OpenAIChatModel` ✓
   - `from agentscope.formatter import OpenAIChatFormatter` ✓
   - `from agentscope.memory import InMemoryMemory` ✓

2. **导入路径验证**：
   - ❌ `from agentscope.agents import` → 错误（应该是单数agent）
   - ❌ `from agentscope.models import` → 错误（应该是单数model）
   - ❌ `from agentscope.model import OpenAIChatFormatter` → 错误（应该从formatter导入）

3. **禁止导入检查**：
   - ❌ `from agentscope.cache import` → 不存在
   - ❌ `disable_generic_caches` → 不存在

### 参数验证

1. **ReActAgent参数检查**：
   - 必须包含：`model=`, `formatter=`, `memory=`

2. **OpenAIChatModel参数检查**：
   - 必须包含：`model_name=`, `api_key=`, `stream=False`
   - 必须包含：`client_args` 中的 `base_url` 和 `default_headers`

## 自动修复功能

### 导入修复

1. **分离混合导入**：
   ```python
   # 修复前：
   from agentscope.model import OpenAIChatModel, OpenAIChatFormatter
   
   # 修复后：
   from agentscope.model import OpenAIChatModel
   from agentscope.formatter import OpenAIChatFormatter
   ```

2. **删除无效导入**：
   - 自动删除 `from agentscope.cache import disable_generic_caches`
   - 自动删除 `disable_generic_caches()` 调用

### 路径修复

- 自动修复 `Path(__file__).parent.parent` → `Path(__file__).parent.parent.parent.parent`
- 自动修复环境变量名：`openrouter_proxy` → `OPENROUTER_BASE_URL`

## 使用方式

### 代码生成流程

1. **读取严格模板**：从 `code_template_strict.py` 读取模板
2. **生成代码**：使用模板作为参考生成代码
3. **自动修复**：应用 `_auto_fix_common_issues()` 修复常见问题
4. **严格验证**：使用 `_validate_config_import()` 验证所有要求
5. **写入文件**：只有通过所有验证的代码才会写入文件

### 验证失败处理

如果验证失败，会返回详细的错误信息：
- 具体缺少什么导入
- 哪个导入路径错误
- 哪个参数缺失
- 如何修复

## 禁止使用的模式

### 错误的导入
```python
# ❌ 错误
from agentscope.model import OpenAIChatModel, OpenAIChatFormatter
from agentscope.agents import ReActAgent
from agentscope.models import OpenAIChatModel
from agentscope.cache import disable_generic_caches
```

### 正确的导入
```python
# ✅ 正确
from agentscope.agent import ReActAgent
from agentscope.model import OpenAIChatModel
from agentscope.formatter import OpenAIChatFormatter
from agentscope.memory import InMemoryMemory
```

## 更新日期

2025-11-19

