# 文件生成问题修复

## 问题分析

用户报告：TaskPlanner 声称生成了文件（如 `teacher_agent.py`, `student1_agent.py` 等），但实际上这些文件并没有生成。

### 根本原因

1. **TaskPlanner 可能没有实际调用 `generate_workflow_code` 工具**
   - 只是声称生成了文件，但没有调用工具
   - 或者调用了工具但失败了，没有正确报告错误

2. **代码生成失败但静默失败**
   - `_generate_code_with_model` 如果失败，只返回空字符串
   - 没有明确的错误信息传递给 TaskPlanner

3. **文件写入失败但没有验证**
   - 文件写入后没有验证文件是否真的存在
   - 没有检查文件大小

## 修复方案

### 1. 改进代码生成错误处理

在 `generate_workflow_code` 中添加了代码生成失败的检查：

```python
if workflow_code is None or not workflow_code.strip():
    if self.code_generation_model and self.formatter:
        workflow_code = await self._generate_code_with_model(task_id, task)
        # 检查代码生成是否成功
        if not workflow_code or not workflow_code.strip():
            return ToolResponse(
                metadata={"success": False, "error": "代码生成失败"},
                content=[
                    TextBlock(
                        type="text",
                        text=f"错误: 代码生成失败，生成的代码为空。任务ID: {task_id}。请检查代码生成模型配置和网络连接。"
                    )
                ]
            )
```

### 2. 改进文件写入验证

在文件写入后添加了验证：

```python
# 确保目录存在
os.makedirs(os.path.dirname(file_path), exist_ok=True)

with open(file_path, "w", encoding="utf-8") as f:
    f.write(cleaned_code)

# 验证文件确实被写入
if not os.path.exists(file_path):
    return ToolResponse(
        metadata={"success": False, "error": "文件写入失败"},
        content=[...]
    )

# 验证文件大小
file_size = os.path.getsize(file_path)
if file_size < 50:
    return ToolResponse(
        metadata={"success": False, "error": "文件过小"},
        content=[...]
    )
```

### 3. 改进异常处理

在 `_generate_code_with_model` 中添加了详细的错误日志：

```python
except Exception as e:
    # 如果生成失败，记录错误并返回空字符串
    import traceback
    error_msg = f"代码生成异常: {str(e)}\n{traceback.format_exc()}"
    print(f"ERROR in _generate_code_with_model for task {task_id}: {error_msg}")
    return ""
```

### 4. 更新系统提示词

明确要求 TaskPlanner 必须实际调用工具：

```
**CRITICAL: You MUST actually call the `generate_workflow_code` tool for each task!**

- **DO NOT** just claim that files were generated - you MUST call the tool
- **DO NOT** describe what files would be generated - you MUST actually generate them
- **After calling the tool, check the response** - if it returns an error, you must fix the issue and try again
- **Verify the tool response** - the tool will return the file path if successful, or an error message if it failed
- **For each task in the workflow_plan.tasks list, you MUST call generate_workflow_code with the correct task_id**
```

## 正确的使用方式

### Step 1: 获取下一个未完成的任务

```python
next_task = get_next_unfinished_task()
# 检查返回的 task_id
```

### Step 2: 为每个任务调用 generate_workflow_code

```python
# 对于每个任务，必须调用工具
for task in workflow_plan.tasks:
    result = generate_workflow_code(task_id=task.task_spec.task_id, workflow_code=None)
    
    # 检查结果
    if result.metadata.get("success") == False:
        # 处理错误
        error = result.content[0].text
        # 修复问题后重试
    else:
        # 成功，继续下一个任务
        file_path = result.metadata.get("file_path")
        print(f"文件已生成: {file_path}")
```

### Step 3: 验证所有文件都已生成

```python
# 检查所有任务是否都有文件
all_have_files = all(
    task.workflow_file_path 
    for task in workflow_plan.tasks
)

if not all_have_files:
    # 找出没有文件的任务
    missing_tasks = [
        task.task_spec.task_id 
        for task in workflow_plan.tasks 
        if not task.workflow_file_path
    ]
    # 为这些任务生成文件
```

## 错误处理

### 错误 1: 代码生成失败

**错误信息**: "错误: 代码生成失败，生成的代码为空。任务ID: {task_id}。请检查代码生成模型配置和网络连接。"

**解决方案**:
1. 检查代码生成模型配置是否正确
2. 检查网络连接
3. 检查 API 密钥是否有效
4. 重试代码生成

### 错误 2: 文件写入失败

**错误信息**: "错误: 文件写入失败，文件不存在: {file_path}"

**解决方案**:
1. 检查目录权限
2. 检查磁盘空间
3. 检查文件路径是否正确

### 错误 3: 文件过小

**错误信息**: "错误: 写入的文件过小（{file_size} 字节），可能写入失败: {file_path}"

**解决方案**:
1. 检查代码生成是否成功
2. 检查代码清理过程是否删除了太多内容
3. 重新生成代码

## 验证清单

在生成工作流后，验证以下内容：

- [ ] 所有任务都调用了 `generate_workflow_code`
- [ ] 每个工具调用都返回了成功响应
- [ ] 所有 `task.workflow_file_path` 都已设置
- [ ] 所有文件都实际存在于文件系统中
- [ ] 所有文件大小都大于 50 字节
- [ ] 所有文件都包含有效的 Python 代码

## 更新日期

2025-11-19

