# 自动修复机制说明

## 问题原因

您运行的是**修复之前生成的旧文件**（时间戳 `workflow_20251119_165608`），这些文件仍然包含错误的代码：
- `from agentscope.cache import disable_generic_caches` - 不存在的模块
- `Path(__file__).parent.parent` - 路径层级不够
- `'openrouter_proxy'` - 环境变量名错误

虽然我们已经添加了验证逻辑，但验证只在**新生成代码时**生效，不会修复已经存在的旧文件。

## 解决方案

### 1. 自动修复机制

我已经添加了 `_auto_fix_common_issues()` 方法，会在代码生成时自动修复以下问题：

1. **删除无效导入**：
   - 自动删除 `from agentscope.cache import disable_generic_caches`
   - 自动删除 `disable_generic_caches()` 调用
   - 自动删除相关注释

2. **修复路径**：
   - 自动将 `Path(__file__).parent.parent` 替换为 `Path(__file__).parent.parent.parent.parent`
   - 自动将变量名 `workflow_dir` 替换为 `project_root`

3. **修复环境变量名**：
   - 自动将 `'openrouter_proxy'` 替换为 `'OPENROUTER_BASE_URL'`
   - 自动修复 `os.getenv('openrouter_proxy'` 为 `os.getenv('OPENROUTER_BASE_URL'`

4. **修复 OpenAIChatFormatter 导入**：
   - 自动将 `from agentscope.model import OpenAIChatFormatter` 修复为 `from agentscope.formatter import OpenAIChatFormatter`
   - 自动分离混合导入（如 `from agentscope.model import OpenAIChatModel, OpenAIChatFormatter`）

5. **修复缺失的导入**：
   - 自动添加缺失的 `InMemoryMemory` 导入（如果使用了 `InMemoryMemory()`）
   - 自动添加缺失的 `Msg` 导入（如果使用了 `Msg(...)`）
   - 自动添加缺失的 `init` 导入（如果使用了 `init(...)`）
   - 自动添加缺失的 `UserAgent` 导入（如果使用了 `UserAgent(...)`）

6. **修复导入顺序**：
   - 自动确保路径设置（`sys.path.insert`）在 config 导入之前
   - 自动重新排序导入语句，确保正确的顺序

7. **修复 Msg role 参数**：
   - 自动检测无效的 `role` 值（如 `"teacher"`, `"student"` 等）
   - 根据 `name` 字段自动推断正确的 `role` 值（`"user"` 或 `"assistant"`）
   - 自动替换为有效的 role 值

### 2. 验证机制

在自动修复后，系统会进行验证：
- 语法验证
- Config导入验证
- 无效导入验证
- 环境变量验证

如果验证失败，会返回详细的错误信息。

## 使用方式

### 新生成的工作流

新生成的工作流代码会自动应用修复，无需手动操作。

### 修复旧文件

如果您需要修复旧文件，可以：

1. **重新生成工作流**（推荐）：
   - 在Web界面中重新输入需求
   - 系统会生成新的、已修复的代码

2. **手动修复旧文件**：
   ```python
   # 删除这些行：
   from agentscope.cache import disable_generic_caches
   disable_generic_caches()
   
   # 修改路径：
   # 从：
   workflow_dir = Path(__file__).parent.parent
   # 改为：
   project_root = Path(__file__).parent.parent.parent.parent
   
   # 修改环境变量：
   # 从：
   OPENROUTER_BASE_URL = os.getenv('openrouter_proxy', ...)
   # 改为：
   OPENROUTER_BASE_URL = os.getenv('OPENROUTER_BASE_URL', ...)
   ```

## 自动修复流程

```
用户输入代码
    ↓
代码格式清理 (_clean_workflow_code)
    ↓
自动修复常见问题 (_auto_fix_common_issues)
    ├─> 删除无效导入
    ├─> 修复路径
    ├─> 修复环境变量名
    ├─> 修复 OpenAIChatFormatter 导入
    ├─> 修复缺失的导入
    ├─> 修复导入顺序
    └─> 修复 Msg role 参数
    ↓
验证代码不为空
    ↓
语法验证 (_validate_python_syntax)
    ↓
Config导入验证 (_validate_config_import)
    ├─> 检查无效导入
    ├─> 检查路径
    ├─> 检查环境变量
    └─> 检查API密钥
    ↓
写入文件
```

## 修复示例

### 修复前（错误代码）：
```python
import sys
import os
from pathlib import Path

workflow_dir = Path(__file__).parent.parent
sys.path.insert(0, str(workflow_dir))

from agentscope.cache import disable_generic_caches
disable_generic_caches()

OPENROUTER_BASE_URL = os.getenv('openrouter_proxy', "https://openrouter.ai/api/v1")
```

### 修复后（正确代码）：
```python
import sys
import os
from pathlib import Path

project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

OPENROUTER_BASE_URL = os.getenv('OPENROUTER_BASE_URL', "https://openrouter.ai/api/v1")
```

## 注意事项

1. **旧文件不会自动修复**：自动修复只在生成新代码时生效
2. **建议重新生成**：如果遇到旧文件错误，建议重新生成工作流
3. **验证仍然重要**：自动修复后仍会进行验证，确保代码正确

## 更新日期

2025-11-19

