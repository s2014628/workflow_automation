# generate_response 工具使用错误修复

## 问题分析

错误信息：`Error: The content must be a string or a list of content blocks.`

### 根本原因

`generate_response` 是 `ReActAgent` 类中的一个工具方法，它期望接收一个**字符串**作为 `response` 参数。如果传入非字符串类型（如字典、列表、对象等），就会导致这个错误。

### 错误示例

```python
# ❌ 错误：传入字典
generate_response(response={"status": "success", "message": "Done"})

# ❌ 错误：传入列表
generate_response(response=["task1", "task2", "task3"])

# ❌ 错误：传入对象
generate_response(response=some_tool_response_object)
```

## 修复方案

### 1. 更新系统提示词

在 `task_planner_sys_prompt.md` 中添加了明确的说明：

```
**CRITICAL: About `generate_response` tool:**
- The `generate_response` tool expects a **string** as the `response` parameter
- **DO NOT** pass dictionaries, lists, or other non-string types
- **DO NOT** pass ToolResponse objects or other complex objects
- **Correct usage**: `generate_response(response="Your text response here")`
- **Wrong usage**: `generate_response(response={"key": "value"})` or `generate_response(response=some_object)`
- If you need to include structured information, convert it to a string first using `str()` or format it as text
```

### 2. 正确的使用方式

#### ✅ 正确示例 1: 简单文本响应
```python
generate_response(response="工作流已成功生成！所有任务都已完成。")
```

#### ✅ 正确示例 2: 格式化文本响应
```python
response_text = f"""
✅ 工作流生成完成！

生成的文件：
- workflow_task1.py
- workflow_task2.py
- workflow_task3.py

所有任务状态：Done
"""
generate_response(response=response_text)
```

#### ✅ 正确示例 3: 包含结构化信息（转换为字符串）
```python
# 如果有结构化数据需要返回
result = {
    "status": "success",
    "files": ["file1.py", "file2.py"],
    "total_lines": 500
}

# 转换为字符串格式
response_text = f"""
✅ 工作流生成成功！

状态: {result['status']}
生成的文件: {', '.join(result['files'])}
总代码行数: {result['total_lines']}
"""
generate_response(response=response_text)
```

#### ✅ 正确示例 4: 使用 str() 转换
```python
# 如果必须传递对象，先转换为字符串
some_object = get_some_result()
generate_response(response=str(some_object))
```

## generate_response 方法说明

`generate_response` 是 `ReActAgent` 类提供的一个工具方法，用于生成最终响应。它的实现如下：

```python
def generate_response(
    self,
    response: str,  # 必须是字符串！
    **kwargs: Any,
) -> ToolResponse:
    """Generate a response.
    
    Args:
        response (`str`): Your response to the user.
    """
    response_msg = Msg(
        self.name,
        response,  # 这里会创建Msg对象，content必须是字符串或content blocks列表
        "assistant",
    )
    # ... 返回 ToolResponse
```

## 常见错误场景

### 场景 1: 直接返回字典
```python
# ❌ 错误
result = {"status": "done"}
generate_response(response=result)

# ✅ 正确
result = {"status": "done"}
generate_response(response=f"状态: {result['status']}")
```

### 场景 2: 直接返回列表
```python
# ❌ 错误
files = ["file1.py", "file2.py"]
generate_response(response=files)

# ✅ 正确
files = ["file1.py", "file2.py"]
generate_response(response=f"生成的文件: {', '.join(files)}")
```

### 场景 3: 返回 ToolResponse 对象
```python
# ❌ 错误
tool_result = some_tool_function()
generate_response(response=tool_result)

# ✅ 正确
tool_result = some_tool_function()
# 提取文本内容
if hasattr(tool_result, 'get_text_content'):
    text = tool_result.get_text_content()
else:
    text = str(tool_result)
generate_response(response=text)
```

## 最佳实践

1. **始终使用字符串**：`generate_response` 的 `response` 参数必须是字符串
2. **格式化复杂信息**：如果有结构化数据，先格式化为易读的文本
3. **使用 f-string**：利用 f-string 方便地格式化响应文本
4. **提取文本内容**：如果从其他对象获取内容，使用 `get_text_content()` 或 `str()` 转换
5. **保持简洁清晰**：响应文本应该清晰、易读，包含关键信息

## 更新日期

2025-11-19

