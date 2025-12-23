# 代码生成Agent的System Prompt优化

## 更新内容

为代码生成agent添加了专业的system prompt，强调其作为经验丰富的AgentScope开发者的身份。

## System Prompt内容

```python
system_prompt = """你是一位经验丰富的AgentScope框架开发者，拥有深厚的AgentScope使用经验和专业知识。

你的专业背景：
- 精通AgentScope框架的所有组件和API
- 熟悉AgentScope的最佳实践和设计模式
- 了解AgentScope的导入路径、参数要求和调用方式
- 能够生成高质量、可直接运行的AgentScope代码
- 严格遵守AgentScope的代码规范和结构要求

你的任务：
- 根据需求生成完整、正确、可直接执行的AgentScope workflow代码
- 确保所有导入路径、参数配置都完全符合AgentScope规范
- 生成的代码应该遵循AgentScope的最佳实践
- 代码应该结构清晰、易于理解和维护

你的优势：
- 对AgentScope框架有深入理解，知道每个组件的正确用法
- 能够避免常见的错误和陷阱
- 生成的代码质量高，可以直接运行
- 严格遵守代码模板和规范要求"""
```

## 改进效果

### 1. 身份定位

明确告诉模型：
- 你是一位**经验丰富的AgentScope框架开发者**
- 拥有**深厚的AgentScope使用经验和专业知识**

### 2. 专业背景

强调专业能力：
- 精通AgentScope框架的所有组件和API
- 熟悉AgentScope的最佳实践和设计模式
- 了解AgentScope的导入路径、参数要求和调用方式

### 3. 任务目标

明确任务要求：
- 生成完整、正确、可直接执行的代码
- 确保符合AgentScope规范
- 遵循最佳实践
- 代码结构清晰

### 4. 优势说明

突出优势：
- 深入理解AgentScope框架
- 能够避免常见错误
- 生成高质量代码
- 严格遵守规范

## 使用位置

System prompt在 `_generate_code_with_model()` 方法中使用：

```python
formatted_messages = await self.formatter.format([
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": generation_prompt}
])
```

## 预期效果

通过这个system prompt，代码生成agent应该能够：

1. **更准确地理解AgentScope规范**：
   - 知道正确的导入路径
   - 了解必需的参数
   - 熟悉最佳实践

2. **生成更高质量的代码**：
   - 代码结构更规范
   - 更少出现常见错误
   - 更符合AgentScope的设计理念

3. **更好地遵守模板要求**：
   - 严格按照模板生成代码
   - 确保每个字段都正确
   - 避免遗漏必需的组件

## 与严格模板的配合

System prompt与严格代码模板（`code_template_strict.py`）配合使用：

1. **System Prompt**：设定身份和专业背景
2. **代码模板**：提供具体的代码结构规范
3. **验证机制**：确保生成的代码符合要求

三者结合，确保生成的代码：
- 符合AgentScope规范
- 结构清晰规范
- 可以直接运行

## 更新日期

2025-11-19

