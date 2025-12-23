# 无效导入问题修复说明

## 问题分析

生成的工作流代码无法运行，出现错误：
```
ModuleNotFoundError: No module named 'agentscope.cache'
```

### 根本原因

1. **使用了不存在的模块**：
   - 代码中使用了 `from agentscope.cache import disable_generic_caches`
   - AgentScope中没有 `agentscope.cache` 模块
   - `disable_generic_caches()` 函数不存在

2. **路径仍然错误**：
   - 代码中使用了 `Path(__file__).parent.parent`，只能到达 `workflow_workspace/generated_workflows`
   - 实际需要 `Path(__file__).parent.parent.parent.parent` 才能到达项目根目录

3. **环境变量名错误**：
   - 代码中使用了 `os.getenv('openrouter_proxy', ...)`
   - 应该使用 `os.getenv('OPENROUTER_BASE_URL', ...)`

## 修复方案

### 1. 更新代码验证 (`_workflow_generator_manager.py`)

在 `_validate_config_import()` 方法中添加检查：
- 检查是否使用了 `agentscope.cache` 或 `disable_generic_caches`
- 检查环境变量名是否正确
- 检查路径是否使用 `.parent.parent.parent.parent`

### 2. 更新系统提示词 (`task_planner_sys_prompt.md`)

明确禁止使用不存在的模块：
- 不要使用 `agentscope.cache` 或 `disable_generic_caches()`
- 使用正确的环境变量名：`OPENROUTER_BASE_URL`（不是 `openrouter_proxy`）

### 3. 更新代码生成提示词 (`_workflow_generator_manager.py`)

在 `_generate_code_with_model()` 方法中添加：
- 明确禁止使用不存在的模块
- 强调使用正确的环境变量名

## 正确的代码模板

生成的工作流代码必须包含：

```python
import sys
import os
from pathlib import Path

# 文件结构：workflow_automation/workflow_workspace/generated_workflows/workflow_TIMESTAMP/file.py
# 需要向上4层：file.py -> workflow_TIMESTAMP -> generated_workflows -> workflow_workspace -> workflow_automation (根目录)
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, DEFAULT_MODEL
except ImportError:
    # Fallback to environment variables
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")  # 注意：使用 OPENROUTER_BASE_URL
    DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "qwen/qwen3-32b")
    if not OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY not found! Please check config.py or set OPENROUTER_API_KEY environment variable.")

from agentscope.agent import ReActAgent
from agentscope.model import OpenAIChatModel
from agentscope.formatter import OpenAIChatFormatter
# 注意：不要导入 agentscope.cache 或使用 disable_generic_caches()，这些不存在！

# 创建模型
model = OpenAIChatModel(
    model_name=DEFAULT_MODEL,
    api_key=OPENROUTER_API_KEY,
    stream=False,
    client_args={
        'base_url': OPENROUTER_BASE_URL,
        'default_headers': {
            'HTTP-Referer': 'https://github.com/agentscope-ai/agentscope',
            'X-Title': 'Agent Name'
        },
        'timeout': 300.0,
        'max_retries': 3
    }
)

# 创建agent
agent = ReActAgent(
    name="AgentName",
    sys_prompt="Your system prompt",
    model=model,
    formatter=OpenAIChatFormatter()
)

if __name__ == '__main__':
    import asyncio
    asyncio.run(agent())
```

## 禁止使用的模块和函数

以下模块和函数在AgentScope中**不存在**，**禁止使用**：

1. ❌ `agentscope.cache` - 不存在
2. ❌ `disable_generic_caches()` - 不存在
3. ❌ `agentscope.cache.disable_generic_caches()` - 不存在

## 验证机制

现在系统会自动验证生成的代码：
1. **语法验证**：使用 `ast.parse()` 验证Python语法
2. **Config导入验证**：检查是否包含正确的导入和路径设置
3. **无效导入验证**：检查是否使用了不存在的模块
4. **环境变量验证**：检查环境变量名是否正确
5. **API密钥验证**：确保OPENROUTER_API_KEY存在

如果验证失败，会返回详细的错误信息，包括：
- 具体使用了哪些无效的模块
- 应该如何修复
- 正确的代码模板

## 常见错误

### 错误1：使用不存在的模块
```python
# ❌ 错误
from agentscope.cache import disable_generic_caches
disable_generic_caches()
```

**修复**：删除这些行，它们不是必需的。

### 错误2：路径层级不够
```python
# ❌ 错误
workflow_dir = Path(__file__).parent.parent
sys.path.insert(0, str(workflow_dir))
```

**修复**：
```python
# ✅ 正确
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))
```

### 错误3：环境变量名错误
```python
# ❌ 错误
OPENROUTER_BASE_URL = os.getenv('openrouter_proxy', "https://openrouter.ai/api/v1")
```

**修复**：
```python
# ✅ 正确
OPENROUTER_BASE_URL = os.getenv('OPENROUTER_BASE_URL', "https://openrouter.ai/api/v1")
```

## 更新日期

2025-11-19

