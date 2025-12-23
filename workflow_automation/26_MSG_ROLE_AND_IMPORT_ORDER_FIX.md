# Msg Role 参数和导入顺序修复

**日期**: 2025-11-19  
**版本**: v1.0  
**状态**: ✅ 已完成

## 📋 问题概述

### 问题 1: Msg 的 role 参数无效导致 AssertionError

**错误信息**:
```
File ".../workflow_task4.py", line 39, in main
    initial_msg = Msg(name="Teacher", content="...", role="teacher")
File ".../agentscope/message/_message_base.py", line 61, in __init__
    assert role in ["user", "assistant", "system"]
AssertionError
```

**根本原因**:
- AgentScope 的 `Msg` 类的 `role` 参数只能是 `"user"`, `"assistant"`, 或 `"system"` 之一
- 生成的代码使用了自定义角色值（如 `"teacher"`, `"student"` 等），导致运行时错误
- LLM 在生成代码时混淆了 `name` 和 `role` 字段的用途

### 问题 2: Config 导入顺序错误导致 ModuleNotFoundError

**错误信息**:
```
ModuleNotFoundError: No module named 'config'
```

**根本原因**:
- 生成的代码中 `from config import ...` 语句出现在 `sys.path.insert` 之前
- 由于路径尚未设置，Python 无法找到 `config.py` 模块
- 正确的顺序应该是：先设置路径，再导入 config

## 🔧 修复方案

### 修复 1: Msg Role 参数自动修复

#### 1.1 代码生成提示词增强

在 `_generate_code_with_model` 的 `generation_prompt` 中添加了详细的 `Msg` role 参数说明：

**位置**: `planning_tools/_workflow_generator_manager.py` (第 473-502 行)

**新增内容**:
- 明确列出允许的 role 值：`"user"`, `"assistant"`, `"system"`
- 明确禁止的值：`"teacher"`, `"student"`, `"admin"` 等
- 提供正确和错误的用法示例
- 说明 `name` 和 `role` 的区别：
  - `name`: 可以是任意字符串，用于区分不同身份（如 "Teacher", "Student1"）
  - `role`: 只能是标准值，用于标识消息类型

**示例**:
```python
# ✅ 正确：使用 name 字段区分不同身份，role 使用标准值
teacher_msg = Msg(name="Teacher", content="Hello students", role="user")
student_msg = Msg(name="Student1", content="Hello teacher", role="user")
agent_msg = Msg(name="Assistant", content="I can help", role="assistant")

# ❌ 错误：role 不能是自定义值
teacher_msg = Msg(name="Teacher", content="Hello", role="teacher")  # AssertionError!
```

#### 1.2 自动修复逻辑

在 `_auto_fix_common_issues` 函数中添加了第 10 步：自动修复无效的 role 参数

**位置**: `planning_tools/_workflow_generator_manager.py` (第 990-1027 行)

**修复逻辑**:
1. 使用正则表达式检测所有 `Msg(...)` 调用中的 `role` 参数
2. 如果 `role` 不是有效值（`"user"`, `"assistant"`, `"system"`），自动修复：
   - 如果 `name` 字段包含 "agent", "assistant", "bot", "ai" 等关键词，使用 `"assistant"`
   - 否则使用 `"user"`（默认值）
3. 从后往前替换，避免位置偏移问题

**代码示例**:
```python
# 检测无效 role
msg_pattern = r'Msg\s*\([^)]*role\s*=\s*["\']([^"\']+)["\']'
matches = re.finditer(msg_pattern, code)

for match in reversed(list(matches)):
    invalid_role = match.group(1)
    if invalid_role not in ["user", "assistant", "system"]:
        # 根据 name 字段推断正确的 role
        name_match = re.search(r'name\s*=\s*["\']([^"\']+)["\']', line)
        if name_match:
            name_value = name_match.group(1).lower()
            if any(keyword in name_value for keyword in ["agent", "assistant", "bot", "ai"]):
                correct_role = "assistant"
            else:
                correct_role = "user"
        else:
            correct_role = "user"
        
        # 替换无效的 role 值
        old_role_pattern = r'role\s*=\s*["\']' + re.escape(invalid_role) + r'["\']'
        new_role = f'role="{correct_role}"'
        lines[line_num] = re.sub(old_role_pattern, new_role, lines[line_num])
```

#### 1.3 验证逻辑增强

在 `_validate_config_import` 函数中添加了检查：

**位置**: `planning_tools/_workflow_generator_manager.py` (第 1098-1111 行)

**验证逻辑**:
- 检测所有 `Msg` 调用中的无效 `role` 值
- 只记录警告日志，不阻止生成（因为自动修复会处理）
- 提供详细的错误信息，包括行号和无效值

### 修复 2: Config 导入顺序自动修复

#### 2.1 代码生成提示词增强

在 `_generate_code_with_model` 的 `generation_prompt` 中添加了明确的导入顺序说明：

**位置**: `planning_tools/_workflow_generator_manager.py` (第 383-431 行)

**新增内容**:
- 明确说明 config.py 的位置：`workflow_automation/config.py`（项目根目录）
- 明确说明生成文件的位置和路径层级关系
- 提供正确的代码顺序示例
- 提供错误的代码顺序示例（禁止）

**正确的代码顺序**:
```python
# 1. 标准库导入
import sys
import os
from pathlib import Path

# 2. 路径设置（必须在 config 导入之前！）
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

# 3. Config导入（在路径设置之后）
try:
    from config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, DEFAULT_MODEL
except ImportError:
    ...

# 4. AgentScope导入
from agentscope import init
...
```

**错误的代码顺序**:
```python
# ❌ 错误：config 导入在路径设置之前
try:
    from config import ...  # 无法找到 config.py！
except ImportError:
    ...
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))
```

#### 2.2 自动修复逻辑

在 `_auto_fix_common_issues` 函数中添加了第 9 步：修复导入顺序

**位置**: `planning_tools/_workflow_generator_manager.py` (第 846-988 行)

**修复逻辑**:
1. 检测 `config` 导入和路径设置的位置
2. 如果 `config` 导入在路径设置之前，自动重新排序：
   - 提取路径设置块（包括注释、import sys、from pathlib、Path 设置、sys.path.insert）
   - 提取 config 导入块（包括 try-except 块）
   - 将路径设置块移到 config 导入块之前
   - 在正确的位置插入（在标准库导入之后，AgentScope导入之前）

**代码示例**:
```python
# 找到 config 导入和路径设置的位置
if ("from config import" in code or "import config" in code) and "sys.path.insert" in code:
    # 检测顺序
    if config_import_start < path_setup_start:
        # 提取块
        path_block = lines[path_setup_start:path_setup_end + 1]
        config_block = lines[config_import_start:config_import_end + 1]
        
        # 重新排序
        new_lines = (
            remaining_lines[:insert_pos] + 
            path_block + 
            [''] + 
            config_block + 
            [''] + 
            remaining_lines[insert_pos:]
        )
```

## ✅ 修复效果

### Msg Role 参数修复

1. **生成阶段**: LLM 根据明确的提示词生成正确的 `role` 值
2. **自动修复阶段**: 如果生成了无效的 `role` 值，自动修复逻辑会将其修复为有效值
3. **验证阶段**: 检测到无效值会记录警告，但不会阻止生成（因为会自动修复）

**测试结果**:
- ✅ 正确检测到 `role="teacher"` 是无效值
- ✅ 根据 `name="Teacher"` 推断出应该使用 `role="user"`
- ✅ 成功将 `role="teacher"` 替换为 `role="user"`

### Config 导入顺序修复

1. **生成阶段**: LLM 根据明确的路径信息和顺序要求生成代码
2. **自动修复阶段**: 如果生成的代码顺序错误，自动修复逻辑会重新排序
3. **验证阶段**: 验证代码是否包含正确的导入和顺序

**修复效果**:
- ✅ 确保路径设置在 config 导入之前
- ✅ 即使 LLM 生成顺序错误，自动修复也会纠正
- ✅ 明确知道 config.py 的位置和路径层级关系

## 📊 影响范围

### 修改的文件

1. **planning_tools/_workflow_generator_manager.py**
   - `_generate_code_with_model`: 更新代码生成提示词（第 383-502 行）
   - `_auto_fix_common_issues`: 添加自动修复逻辑（第 846-1027 行）
   - `_validate_config_import`: 添加验证逻辑（第 1098-1111 行）

### 影响的组件

- **代码生成**: 生成的代码将始终使用有效的 `role` 值和正确的导入顺序
- **自动修复**: 自动修复机制现在可以处理这两种常见错误
- **验证机制**: 验证逻辑可以检测并警告这些问题

## 🧪 测试验证

### 测试用例 1: Msg Role 参数修复

**输入代码**:
```python
initial_msg = Msg(name="Teacher", content="Hello", role="teacher")
```

**修复后**:
```python
initial_msg = Msg(name="Teacher", content="Hello", role="user")
```

**验证**: ✅ 通过

### 测试用例 2: Config 导入顺序修复

**输入代码**:
```python
try:
    from config import OPENROUTER_API_KEY
except ImportError:
    ...
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))
```

**修复后**:
```python
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from config import OPENROUTER_API_KEY
except ImportError:
    ...
```

**验证**: ✅ 通过

## 📝 最佳实践

### 使用 Msg 时

1. **始终使用标准 role 值**:
   - `"user"`: 用户消息
   - `"assistant"`: 助手/Agent 消息
   - `"system"`: 系统消息

2. **使用 name 字段区分身份**:
   ```python
   # ✅ 正确
   teacher_msg = Msg(name="Teacher", content="...", role="user")
   student_msg = Msg(name="Student1", content="...", role="user")
   ```

3. **不要混淆 name 和 role**:
   - `name` 可以是任意字符串
   - `role` 只能是标准值

### 导入 config 时

1. **严格按照顺序**:
   - 标准库导入
   - 路径设置
   - Config 导入
   - AgentScope 导入

2. **路径计算**:
   - config.py 位于项目根目录：`workflow_automation/config.py`
   - 生成的文件需要向上 4 层才能到达根目录
   - 使用 `Path(__file__).parent.parent.parent.parent`

## 🔄 后续改进

1. **增强提示词**: 继续优化代码生成提示词，减少错误生成
2. **扩展自动修复**: 添加更多常见错误的自动修复逻辑
3. **改进验证**: 增强验证机制，提供更详细的错误信息
4. **文档完善**: 更新相关文档，确保开发者了解这些修复

## 📚 相关文档

- [19_AUTO_FIX_MECHANISM.md](19_AUTO_FIX_MECHANISM.md) - 自动修复机制说明
- [20_STRICT_CODE_TEMPLATE.md](20_STRICT_CODE_TEMPLATE.md) - 严格代码模板
- [25_IMPORT_ERROR_FIX.md](25_IMPORT_ERROR_FIX.md) - 导入错误修复
- [17_CONFIG_IMPORT_FIX.md](17_CONFIG_IMPORT_FIX.md) - Config 导入修复

