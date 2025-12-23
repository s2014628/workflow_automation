# Web 界面快速启动指南

## 🚀 快速开始

### 1. 启动 AgentScope Studio

```bash
as_studio
```

Studio 会在 `http://localhost:3000` 启动。

### 2. 启动 Web 界面

```bash
cd workflow_automation
python web_interface/run_web.py
```

Web 界面会在 `http://localhost:7860` 启动。

### 3. 使用流程

1. **打开浏览器**访问 `http://localhost:7860`
2. **生成工作流**：
   - 进入"生成工作流"标签页
   - 输入需求，例如："创建一个多Agent对话系统"
   - 点击"生成"
3. **启动工作流**：
   - 进入"管理工作流"标签页
   - 刷新列表，复制工作流ID
   - 输入ID，点击"启动"
4. **在 Studio 中交互**：
   - 访问 `http://localhost:3000`
   - 查看和交互生成的工作流

## 📋 完整功能

### 生成工作流
- 通过自然语言描述需求
- 系统自动生成 AgentScope 工作流代码
- 支持多轮对话修改

### 管理工作流
- 查看所有工作流列表
- 启动/停止工作流
- 删除工作流

### 集成 Studio
- 自动启动到 AgentScope Studio
- 在 Studio 中可视化交互
- 实时查看执行状态

## 💡 示例

### 示例1：生成多Agent对话系统

**输入**：
```
创建一个多Agent对话系统，包含一个老师和两个学生讨论学习计划
```

**系统会**：
1. 分析需求
2. 生成工作流代码
3. 返回工作流ID

**然后**：
1. 复制工作流ID
2. 在"管理工作流"中启动
3. 在 Studio 中查看和交互

### 示例2：修改工作流

如果生成的工作流不符合需求，继续对话：

**输入**：
```
这个工作流需要添加一个评估agent来评估学习计划的质量
```

**系统会**：
1. 理解修改需求
2. 生成新的工作流
3. 返回新的工作流ID

## 🔧 配置

所有配置都在 `config.py` 中：

- `OPENROUTER_API_KEY`：API 密钥
- `OPENROUTER_BASE_URL`：API 地址
- `DEFAULT_MODEL`：默认模型
- `WORKFLOW_WORKSPACE_DIR`：工作流保存目录

## 📝 注意事项

1. **Studio 必须先启动**：工作流需要 Studio 才能运行
2. **生成时间**：复杂工作流可能需要几分钟生成
3. **端口**：默认使用 7860（Gradio）和 3000（Studio）
4. **工作流文件**：保存在 `workflow_workspace/generated_workflows/` 目录

## 🐛 故障排除

### 问题：Web 界面无法启动
**解决**：
```bash
pip install gradio
```

### 问题：工作流启动失败
**解决**：
1. 检查 Studio 是否运行：`curl http://localhost:3000`
2. 检查工作流文件是否存在
3. 查看错误消息

### 问题：导入错误
**解决**：
```bash
cd workflow_automation
python web_interface/run_web.py
```

## 📚 更多信息

- 详细文档：`web_interface/README.md`
- Studio 使用指南：`11_STUDIO_USAGE.md`
- 系统架构：`04_ARCHITECTURE.md`

