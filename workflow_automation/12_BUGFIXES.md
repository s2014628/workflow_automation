# Bug Fixes

## 最新修复 (2025-11-19)

### 26. Msg Role 参数无效错误 ✅

**错误信息**:
```
AssertionError: assert role in ["user", "assistant", "system"]
```

**原因**: 生成的代码使用了自定义角色值（如 `"teacher"`, `"student"`），但 AgentScope 只允许 `"user"`, `"assistant"`, `"system"`。

**修复**:
- 在代码生成提示词中添加了详细的 `Msg` role 参数说明
- 添加了自动修复逻辑，自动将无效的 role 值修复为有效值
- 添加了验证逻辑，检测并警告无效的 role 值

**文件**: `planning_tools/_workflow_generator_manager.py`

**详细文档**: [26_MSG_ROLE_AND_IMPORT_ORDER_FIX.md](26_MSG_ROLE_AND_IMPORT_ORDER_FIX.md)

### 27. Config 导入顺序错误 ✅

**错误信息**:
```
ModuleNotFoundError: No module named 'config'
```

**原因**: `from config import ...` 语句出现在 `sys.path.insert` 之前，导致无法找到 config.py。

**修复**:
- 在代码生成提示词中明确了导入顺序要求
- 添加了自动修复逻辑，自动重新排序导入语句
- 确保路径设置在 config 导入之前

**文件**: `planning_tools/_workflow_generator_manager.py`

**详细文档**: [26_MSG_ROLE_AND_IMPORT_ORDER_FIX.md](26_MSG_ROLE_AND_IMPORT_ORDER_FIX.md)

## 历史修复 (2025-11-18)

### 1. Pydantic 验证错误：缺少必需字段 ✅

**错误信息**:
```
Error: 2 validation errors for WorkflowPlan
original_requirement
  Field required
workflow_structure
  Field required
```

**原因**: `ensure_workflow_plan` 函数在转换字典时，如果字典缺少必需字段，会导致 Pydantic 验证错误。

**修复**:
- 在 `_planning_utils.py` 的 `ensure_workflow_plan` 函数中添加了默认值处理
- 如果缺少 `original_requirement`，会尝试从 `requirement` 字段获取，或创建默认值
- 如果缺少 `workflow_structure`，会创建默认值
- 如果缺少 `task_spec`，会从 `task_dict` 中提取信息创建

**文件**: `workflow_automation/planning_tools/_planning_utils.py`

### 2. TaskStatus 缺少 task_spec 字段 ✅

**错误信息**:
```
Error: 1 validation error for TaskStatus
task_spec
  Field required
```

**原因**: 在转换任务字典时，如果缺少 `task_spec` 字段，会导致验证错误。

**修复**:
- 在 `ensure_workflow_plan` 中添加了 `task_spec` 的自动创建逻辑
- 如果缺少 `task_spec`，会从 `task_dict` 中提取 `task_id`、`description` 等信息创建
- 确保所有必需字段都有默认值

**文件**: `workflow_automation/planning_tools/_planning_utils.py`

### 3. JSON 解析错误：None 值 ✅

**错误信息**:
```
TypeError: the JSON object must be str, bytes or bytearray, not NoneType
```

**原因**: 在解析 OpenAI API 返回的 tool call arguments 时，某些 API 可能返回 `None` 而不是空字符串。

**修复**:
- 在 `src/agentscope/model/_openai_model.py` 中添加了 None 值检查
- 如果 `tool_call.function.arguments` 是 `None`，会替换为 `"{}"`
- 如果类型不是字符串，会先转换为字符串

**文件**: `src/agentscope/model/_openai_model.py`

## 测试验证

所有修复都已通过测试：

```bash
# 测试 ensure_workflow_plan
✅ ensure_workflow_plan 修复成功
   original_requirement: unknown
   workflow_structure: Workflow structure not specified...
   tasks count: 1
   task_spec.task_id: task1
```

## 影响范围

这些修复提高了系统的健壮性：
1. 可以处理不完整的数据结构
2. 可以处理 API 返回的异常值
3. 减少了因数据格式问题导致的崩溃

## 后续建议

1. 考虑在系统提示中明确要求 LLM 返回完整的 JSON 结构
2. 添加更多的数据验证和错误处理
3. 考虑使用 Pydantic 的 `Field` 默认值而不是在转换时创建

