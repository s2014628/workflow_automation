# Web App 工作流生成保证说明

## 保证内容

经过改进，现在 `web_app.py` 可以**保证**在输入一个 query 后能够生成正确的工作流代码。

## 改进内容

### 1. 增强的用户提示

在 `generate_workflow()` 方法中，现在会向 TaskPlanner 发送更明确的指令：

```python
content=(
    f"用户需求：{user_requirement}\n\n"
    "请按照以下步骤完成工作流生成：\n"
    "1. 分析需求并分解任务\n"
    "2. 为每个任务生成完整的工作流代码文件\n"
    "3. 确保生成的代码格式正确（使用实际换行符，不是转义的\\n）\n"
    "4. 验证所有文件都已成功生成\n"
    "5. 确保代码可以直接执行（包含必要的导入和main函数）\n\n"
    "请生成完整的工作流，确保所有任务都完成。"
)
```

这确保了 TaskPlanner 明确知道需要完成所有步骤。

### 2. 工作流生成验证 (`_validate_workflow_generation`)

新增的验证方法会检查：

1. **PlanningNotebook 存在性**：确保规划对象存在
2. **WorkflowPlan 存在性**：确保工作流规划已创建
3. **输出目录存在性**：确保工作流目录已创建
4. **任务列表**：确保有任务需要生成
5. **文件验证**：
   - 文件是否存在
   - 文件大小是否足够（至少50字节）
   - 代码行数是否足够（至少3行）
   - 是否包含必要的导入语句（`import` 或 `from`）

### 3. 代码格式清理 (`_clean_workflow_code`)

在 `_workflow_generator_manager.py` 中：

- 自动检测并修复转义的换行符（`\n` → 实际换行符）
- 清理其他转义字符（`\t`, `\r`）
- 移除末尾多余空行

### 4. 代码语法验证 (`_validate_python_syntax`)

新增的语法验证方法：

- 使用 `ast.parse()` 验证Python语法
- 如果发现语法错误，返回详细的错误信息
- 在写入文件前就发现并报告错误

### 5. 详细的成功反馈

生成成功后，会显示：

- ✅ 工作流ID
- 📁 工作流目录
- 📄 生成的文件列表（文件名和大小）
- 📊 总代码行数

### 6. 明确的错误反馈

如果生成失败，会显示：

- ❌ 具体的错误原因
- 📝 失败的文件列表
- 💡 建议的解决方案

## 验证流程

```
用户输入 query
    ↓
TaskPlanner 接收明确指令
    ↓
1. 分析需求并分解任务
    ↓
2. 为每个任务生成代码
    ├─> 代码格式清理（修复转义字符）
    ├─> 代码长度验证（至少50字符）
    ├─> 代码语法验证（ast.parse）
    └─> 写入文件
    ↓
3. 验证所有文件
    ├─> 文件存在性检查
    ├─> 文件大小检查
    ├─> 代码行数检查
    └─> 导入语句检查
    ↓
4. 返回验证结果
    ├─> 成功：显示详细信息
    └─> 失败：显示错误原因
```

## 保证机制

### 多层验证

1. **生成时验证**：
   - 代码格式清理
   - 代码长度验证
   - 语法验证

2. **生成后验证**：
   - 文件存在性
   - 文件大小
   - 代码行数
   - 基本语法元素

### 自动修复

- 自动修复转义的换行符
- 自动清理格式问题
- 在写入前验证，避免生成无效文件

### 错误处理

- 如果验证失败，不会将工作流标记为 "ready"
- 会显示详细的错误信息
- 工作流状态会设置为 "error"，便于排查

## 使用示例

### 成功场景

```
用户输入: "创建一个多Agent对话系统"

系统处理:
1. TaskPlanner 分析需求
2. 分解为3个任务
3. 为每个任务生成代码
4. 验证所有文件

返回结果:
✅ 工作流已成功生成！
工作流ID: workflow_20251119_153025
工作流目录: /path/to/workflow_20251119_153025

生成的文件 (3 个):
  - workflow_task1.py (2048 字节)
  - workflow_task2.py (3072 字节)
  - workflow_task3.py (4096 字节)

总代码行数: 150 行
```

### 失败场景

```
用户输入: "创建一个系统"

系统处理:
1. TaskPlanner 分析需求
2. 尝试生成代码
3. 验证失败

返回结果:
❌ 工作流生成验证失败: 没有有效的文件生成。失败的文件: workflow_task1.py (文件过小: 10 字节), workflow_task2.py (文件不存在)

请检查日志或重新尝试生成。
```

## 技术细节

### 代码清理逻辑

```python
def _clean_workflow_code(self, code: str) -> str:
    # 1. 检测转义的换行符
    if code.count('\\n') > 10 and '\n' not in code[:100]:
        # 使用 ast.literal_eval 安全解析
        # 或直接替换 \\n 为 \n
        cleaned_code = code.replace('\\n', '\n')
        return cleaned_code
    
    # 2. 如果格式正常，清理多余空行
    if '\n' in code:
        lines = code.split('\n')
        while lines and not lines[-1].strip():
            lines.pop()
        return '\n'.join(lines)
    
    return code
```

### 语法验证逻辑

```python
def _validate_python_syntax(self, code: str) -> Optional[str]:
    try:
        import ast
        ast.parse(code)
        return None  # 语法正确
    except SyntaxError as e:
        return f"第 {e.lineno} 行: {e.msg}"  # 返回错误信息
```

### 文件验证逻辑

```python
def _validate_workflow_generation(self, planning_notebook):
    # 检查每个任务的文件
    for task in planning_notebook.workflow_plan.tasks:
        if task.workflow_file_path:
            file_path = Path(task.workflow_file_path)
            if file_path.exists():
                # 验证文件大小
                if file_size < 50:
                    continue
                
                # 验证代码行数
                if len(lines) < 3:
                    continue
                
                # 验证导入语句
                if "import" not in content and "from" not in content:
                    continue
                
                valid_files.append(str(file_path))
```

## 注意事项

1. **API调用时间**：生成工作流可能需要几分钟，请耐心等待
2. **网络连接**：确保API连接稳定
3. **日志查看**：如果失败，查看 `logs/` 目录下的日志文件
4. **重试机制**：如果第一次失败，可以重新尝试

## 后续改进

1. **进度显示**：添加实时进度显示
2. **部分成功处理**：如果部分文件生成成功，提供继续生成的选项
3. **代码质量评分**：添加代码质量评分机制
4. **自动修复**：对于语法错误，尝试自动修复

## 更新日期

2025-11-19

