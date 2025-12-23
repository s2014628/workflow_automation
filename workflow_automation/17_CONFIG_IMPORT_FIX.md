# Config导入问题修复说明

## 问题分析

生成的工作流代码无法运行，出现错误：
```
openai.AuthenticationError: Error code: 401 - {'error': {'message': 'No auth credentials found', 'code': 401}}
```

### 根本原因

1. **路径计算错误**：
   - 生成的工作流文件位置：`workflow_automation/workflow_workspace/generated_workflows/workflow_TIMESTAMP/file.py`
   - 代码中使用了 `Path(__file__).parent.parent`，只能到达 `workflow_workspace/generated_workflows`
   - 实际需要 `Path(__file__).parent.parent.parent.parent` 才能到达项目根目录 `workflow_automation`

2. **导入失败后的处理不足**：
   - 当 `from config import ...` 失败时，fallback到环境变量
   - 但环境变量可能未设置，导致 `OPENROUTER_API_KEY` 为空字符串
   - 没有明确的错误提示

## 修复方案

### 1. 更新系统提示词 (`built_in_prompts/task_planner_sys_prompt.md`)

明确说明路径计算方式：

```python
# 文件结构：workflow_automation/workflow_workspace/generated_workflows/workflow_TIMESTAMP/file.py
# 需要向上4层：file.py -> workflow_TIMESTAMP -> generated_workflows -> workflow_workspace -> workflow_automation (根目录)
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))
```

添加错误检查：

```python
if not OPENROUTER_API_KEY:
    raise ValueError("OPENROUTER_API_KEY not found in config.py or environment variables!")
```

### 2. 更新代码生成提示词 (`_workflow_generator_manager.py`)

在 `_generate_code_with_model()` 方法中添加详细的API配置导入说明，包括：
- 文件结构说明
- 正确的路径计算方式
- 完整的导入代码示例
- 错误处理要求

### 3. 添加代码验证 (`_workflow_generator_manager.py`)

新增 `_validate_config_import()` 方法，验证生成的代码：
- 是否包含config导入语句
- 是否使用正确的路径（`.parent.parent.parent.parent`）
- 是否包含OPENROUTER_API_KEY
- 是否包含错误处理

### 4. 在代码生成流程中添加验证

在 `generate_workflow_code()` 方法中，在语法验证后添加config导入验证：

```python
# 验证API配置导入
config_import_error = self._validate_config_import(cleaned_code)
if config_import_error:
    return ToolResponse(
        metadata={"success": False, "error": f"API配置导入错误: {config_import_error}"},
        ...
    )
```

## 正确的代码模板

生成的工作流代码必须包含以下内容：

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
    OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
    DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "qwen/qwen3-32b")
    if not OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY not found! Please check config.py or set OPENROUTER_API_KEY environment variable.")

from agentscope.agent import ReActAgent
from agentscope.model import OpenAIChatModel
from agentscope.formatter import OpenAIChatFormatter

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

# ... 其他代码 ...
```

## 验证机制

### 自动验证

1. **语法验证**：使用 `ast.parse()` 验证Python语法
2. **Config导入验证**：检查是否包含正确的导入和路径设置
3. **API密钥验证**：确保OPENROUTER_API_KEY存在

### 验证失败处理

如果验证失败，会返回详细的错误信息，包括：
- 具体缺少什么
- 应该如何修复
- 正确的代码模板

## 文件结构说明

```
workflow_automation/                    # 项目根目录（包含config.py）
├── workflow_workspace/
│   └── generated_workflows/
│       └── workflow_TIMESTAMP/        # 工作流目录
│           └── file.py                # 生成的工作流文件
│               # 需要向上4层才能到达项目根目录
```

路径计算：
- `Path(__file__)` = `workflow_TIMESTAMP/file.py`
- `.parent` = `workflow_TIMESTAMP`
- `.parent.parent` = `generated_workflows`
- `.parent.parent.parent` = `workflow_workspace`
- `.parent.parent.parent.parent` = `workflow_automation` ✅

## 测试验证

修复后，生成的工作流代码应该能够：
1. ✅ 正确导入config.py
2. ✅ 获取OPENROUTER_API_KEY
3. ✅ 创建模型时使用正确的API密钥
4. ✅ 如果导入失败，提供明确的错误信息

## 更新日期

2025-11-19

