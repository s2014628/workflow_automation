# OpenAIChatFormatter 导入错误修复

## 问题分析

总是出现导入错误："'OpenAIChatFormatter' 应该从 'agentscope.formatter' 导入，而不是 'agentscope.model'"

### 根本原因

1. **代码生成模型经常生成错误的导入语句**
   - 将 `OpenAIChatFormatter` 从 `agentscope.model` 导入
   - 或者将 `OpenAIChatModel` 和 `OpenAIChatFormatter` 放在同一行导入

2. **自动修复逻辑可能不够精确**
   - 需要处理各种格式的导入语句
   - 需要处理多行导入、单行导入等情况

## 修复方案

### 1. 改进自动修复逻辑

#### 1.1 行级别修复（更精确）

改进了行级别的修复逻辑，能够处理各种导入格式：

```python
if "from agentscope.model import" in line:
    if "OpenAIChatFormatter" in line:
        # 提取所有导入项
        import_items = line.replace("from agentscope.model import", "").strip()
        items = [item.strip() for item in import_items.split(",")]
        
        # 分离 OpenAIChatModel 和 OpenAIChatFormatter
        model_items = [item for item in items if item != "OpenAIChatFormatter" and item]
        formatter_items = ["OpenAIChatFormatter"] if "OpenAIChatFormatter" in items else []
        
        # 如果有其他模型项，保留它们
        if model_items:
            fixed_lines.append(f"from agentscope.model import {', '.join(model_items)}")
        
        # 添加正确的 Formatter 导入
        if formatter_items:
            fixed_lines.append("from agentscope.formatter import OpenAIChatFormatter")
```

#### 1.2 正则表达式级别修复（更全面）

添加了正则表达式级别的修复，处理多行导入等情况：

```python
import re
pattern = r'from agentscope\.model import\s+([^#\n]*)'
def fix_import_line(match):
    import_content = match.group(1).strip()
    if 'OpenAIChatFormatter' in import_content:
        # 分离导入项
        items = [item.strip() for item in import_content.split(',')]
        model_items = [item for item in items if item != 'OpenAIChatFormatter' and item]
        formatter_items = ['OpenAIChatFormatter'] if 'OpenAIChatFormatter' in items else []
        
        result = []
        if model_items:
            result.append(f'from agentscope.model import {", ".join(model_items)}')
        if formatter_items:
            result.append('from agentscope.formatter import OpenAIChatFormatter')
        return '\n'.join(result) if result else match.group(0)
    return match.group(0)

code = re.sub(pattern, fix_import_line, code)
```

### 2. 验证失败时自动重试修复

在验证失败时，如果错误是关于 OpenAIChatFormatter 导入的，会再次尝试自动修复：

```python
# 验证API配置导入（如果失败，尝试再次自动修复）
config_import_error = self._validate_config_import(cleaned_code)
if config_import_error:
    # 如果错误是关于 OpenAIChatFormatter 导入的，尝试再次修复
    if "OpenAIChatFormatter" in config_import_error and "agentscope.model" in config_import_error:
        # 再次运行自动修复
        cleaned_code = self._auto_fix_common_issues(cleaned_code)
        # 再次验证
        config_import_error = self._validate_config_import(cleaned_code)
```

### 3. 强化代码生成提示词

在代码生成提示词中更加强调正确的导入方式：

```
2. **AgentScope导入路径（严格规定，必须严格遵守）**：
   - ✅ `from agentscope.agent import ReActAgent` (单数agent，不是agents)
   - ✅ `from agentscope.model import OpenAIChatModel` (单数model，不是models)
   - ✅ `from agentscope.formatter import OpenAIChatFormatter` (从formatter导入，不是从model导入)
   - ❌ **绝对禁止**：`from agentscope.model import OpenAIChatFormatter` (这是错误的！会导致导入失败！)
   - ❌ **绝对禁止**：`from agentscope.model import OpenAIChatModel, OpenAIChatFormatter` (这是错误的！必须分开导入！)
   
   **CRITICAL**: OpenAIChatFormatter 必须从 agentscope.formatter 导入，绝对不能从 agentscope.model 导入！
   如果同时导入 OpenAIChatModel 和 OpenAIChatFormatter，必须使用两行：
   ```python
   from agentscope.model import OpenAIChatModel
   from agentscope.formatter import OpenAIChatFormatter
   ```
```

## 修复流程

1. **代码生成** → 使用专门的代码生成模型生成代码
2. **代码清理** → 清理转义字符等格式问题
3. **自动修复（第一轮）** → 修复常见问题，包括导入错误
4. **自动修复（第二轮，正则表达式）** → 使用正则表达式进行更全面的修复
5. **语法验证** → 验证Python语法
6. **导入验证** → 验证导入是否正确
   - 如果失败且错误是关于 OpenAIChatFormatter 的，再次运行自动修复
   - 再次验证
7. **文件写入** → 写入文件

## 支持的修复场景

### 场景 1: 单行混合导入
```python
# 错误
from agentscope.model import OpenAIChatModel, OpenAIChatFormatter

# 修复后
from agentscope.model import OpenAIChatModel
from agentscope.formatter import OpenAIChatFormatter
```

### 场景 2: 只有 Formatter 错误导入
```python
# 错误
from agentscope.model import OpenAIChatFormatter

# 修复后
from agentscope.formatter import OpenAIChatFormatter
```

### 场景 3: 多行导入（带注释）
```python
# 错误
from agentscope.model import (
    OpenAIChatModel,
    OpenAIChatFormatter
)

# 修复后
from agentscope.model import OpenAIChatModel
from agentscope.formatter import OpenAIChatFormatter
```

## 测试用例

### 测试 1: 基本修复
```python
# 输入
code = "from agentscope.model import OpenAIChatModel, OpenAIChatFormatter"

# 预期输出
fixed = """from agentscope.model import OpenAIChatModel
from agentscope.formatter import OpenAIChatFormatter"""
```

### 测试 2: 只有 Formatter
```python
# 输入
code = "from agentscope.model import OpenAIChatFormatter"

# 预期输出
fixed = "from agentscope.formatter import OpenAIChatFormatter"
```

### 测试 3: 多行格式
```python
# 输入
code = """from agentscope.model import (
    OpenAIChatModel,
    OpenAIChatFormatter
)"""

# 预期输出
fixed = """from agentscope.model import OpenAIChatModel
from agentscope.formatter import OpenAIChatFormatter"""
```

## 更新日期

2025-11-19

