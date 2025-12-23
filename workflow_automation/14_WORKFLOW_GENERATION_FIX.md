# 工作流生成问题修复说明

## 问题描述

开发人员反馈生成的工作流文件一直无法运行，主要问题是：

1. **代码格式错误**：生成的工作流文件中，所有代码都在一行上，换行符被转义成了 `\n` 字符串
2. **无法执行**：由于代码格式错误，Python无法正确解析和执行代码
3. **空工作流**：某些情况下生成的工作流文件内容为空或过短

### 问题示例

**错误格式**（所有代码在一行，换行符被转义）：
```python
import sys\nimport os\nfrom pathlib import Path\n\nsys.path.insert(0, str(Path(__file__).parent.parent.parent))\n\ntry:\n    from config import OPENROUTER_API_KEY\n...
```

**正确格式**（应该有的格式）：
```python
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

try:
    from config import OPENROUTER_API_KEY
    ...
```

## 根本原因

1. **LLM生成代码时**：某些情况下，LLM会将代码作为字符串字面量生成，导致换行符被转义
2. **代码写入时**：没有对转义的换行符进行处理和转换
3. **缺少验证**：没有验证生成的代码格式是否正确

## 解决方案

### 1. 添加代码清理功能

在 `_workflow_generator_manager.py` 中添加了 `_clean_workflow_code()` 方法：

```python
def _clean_workflow_code(self, code: str) -> str:
    """清理和修复工作流代码格式
    
    主要处理：
    1. 将转义的换行符（\\n）转换为实际换行符
    2. 移除多余的转义字符
    3. 确保代码格式正确
    4. 验证代码完整性
    """
```

**处理逻辑**：
- 检测代码中是否包含大量转义的换行符（`\n`）
- 如果检测到转义问题，使用 `ast.literal_eval()` 安全地解析字符串
- 如果解析失败，直接替换 `\n` 为实际换行符
- 清理其他转义字符（`\t`, `\r`）
- 移除末尾多余的空行

### 2. 添加代码验证

在 `generate_workflow_code()` 和 `update_workflow_code()` 方法中添加了验证：

```python
# 验证代码不为空
if not cleaned_code or len(cleaned_code.strip()) < 50:
    return ToolResponse(
        metadata={"success": False, "error": "生成的代码为空或过短"},
        content=[...]
    )
```

**验证内容**：
- 检查代码是否为空
- 检查代码长度是否足够（至少50个字符）
- 如果验证失败，返回明确的错误信息

### 3. 改进系统提示词

在 `task_planner_sys_prompt.md` 中添加了明确的代码格式要求：

```
**CRITICAL: Code Format Requirements**:
- **NEVER use escaped newlines (\\n) in the code string**
- **ALWAYS provide code with actual newlines and proper indentation**
- **The code string should be directly executable Python code, not a string representation**
```

**包含示例**：
- 正确格式的示例
- 错误格式的示例（明确禁止）
- 强调代码必须是可直接执行的Python代码

## 修复内容

### 修改的文件

1. **`planning_tools/_workflow_generator_manager.py`**
   - 添加 `_clean_workflow_code()` 方法
   - 在 `generate_workflow_code()` 中调用清理方法
   - 在 `update_workflow_code()` 中调用清理方法
   - 添加代码验证逻辑
   - 改进错误信息，包含代码行数统计

2. **`built_in_prompts/task_planner_sys_prompt.md`**
   - 添加代码格式要求说明
   - 添加正确和错误格式的示例
   - 强调代码格式的重要性

## 使用说明

### 自动处理

修复后，系统会自动：
1. 检测代码中的转义问题
2. 自动修复转义的换行符
3. 验证代码格式和长度
4. 如果修复失败，返回明确的错误信息

### 验证生成的工作流

生成工作流后，可以检查：
1. **文件格式**：打开生成的工作流文件，确认代码有正确的换行和缩进
2. **文件大小**：确认文件不为空（至少50个字符）
3. **代码行数**：系统会在生成信息中显示代码行数
4. **语法检查**：可以尝试 `python -m py_compile workflow_xxx.py` 检查语法

### 如果仍然有问题

如果生成的工作流仍然有问题：

1. **检查错误信息**：查看系统返回的错误信息，了解具体问题
2. **查看日志**：检查 `logs/` 目录下的日志文件
3. **手动修复**：如果自动修复失败，可以手动编辑生成的文件
4. **重新生成**：尝试重新生成工作流，系统会使用改进的提示词

## 测试建议

### 测试用例

1. **基本工作流生成**
   ```bash
   # 生成一个简单的工作流
   python main.py
   # 输入：创建一个多Agent对话系统
   ```

2. **验证生成的文件**
   ```bash
   # 检查文件格式
   cat workflow_workspace/generated_workflows/workflow_*/workflow_*.py | head -20
   
   # 检查语法
   python -m py_compile workflow_workspace/generated_workflows/workflow_*/workflow_*.py
   ```

3. **执行生成的工作流**
   ```bash
   # 尝试执行生成的工作流
   cd workflow_workspace/generated_workflows/workflow_*/
   python workflow_*.py
   ```

## 后续改进

1. **更智能的代码检测**：改进转义字符检测逻辑，更准确地识别问题
2. **代码格式化**：使用 `black` 或 `autopep8` 自动格式化生成的代码
3. **语法验证**：在生成后立即验证Python语法
4. **代码质量检查**：检查导入、函数定义等关键元素

## 相关文件

- `planning_tools/_workflow_generator_manager.py` - 代码生成管理器
- `built_in_prompts/task_planner_sys_prompt.md` - 系统提示词
- `workflow_workspace/generated_workflows/` - 生成的工作流目录

## 更新日期

2025-11-19

