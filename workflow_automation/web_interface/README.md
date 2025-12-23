# Workflow Automation Web Interface

基于 Gradio 的 Web 界面，用于生成、启动和管理 AgentScope 工作流。

## 功能特性

- 💬 **对话式工作流生成**：通过自然语言描述需求，系统自动生成工作流代码
- 🚀 **一键启动**：生成的工作流可以直接启动到 AgentScope Studio
- 📋 **工作流管理**：查看、启动、停止、删除工作流
- 🔄 **持续改进**：如果生成的工作流不符合需求，可以继续对话进行修改

## 快速开始

### 1. 安装依赖

```bash
pip install gradio
```

### 2. 确保 AgentScope Studio 正在运行

```bash
as_studio
```

Studio 会在 `http://localhost:3000` 启动。

### 3. 启动 Web 界面

```bash
cd workflow_automation
python web_interface/run_web.py
```

或者：

```bash
cd workflow_automation/web_interface
python web_app.py
```

Web 界面会在 `http://localhost:7860` 启动。

## 使用指南

### 生成工作流

1. 打开 Web 界面，进入"生成工作流"标签页
2. 在输入框中描述您的工作流需求，例如：
   ```
   创建一个多Agent对话系统，包含一个老师和两个学生讨论学习计划
   ```
3. 点击"生成"按钮或按 Enter
4. 系统会自动生成工作流代码，并显示工作流ID

### 启动工作流

1. 进入"管理工作流"标签页
2. 点击"刷新列表"查看所有工作流
3. 复制要启动的工作流ID
4. 在"工作流ID"输入框中输入ID
5. 点击"启动"按钮
6. 工作流会在 AgentScope Studio 中启动
7. 访问 `http://localhost:3000` 查看和交互

### 修改工作流

如果生成的工作流不符合需求：

1. 在"生成工作流"标签页中继续对话
2. 描述需要修改的内容，例如：
   ```
   这个工作流需要添加一个评估agent来评估学习计划的质量
   ```
3. 系统会根据您的反馈生成新的工作流

### 管理工作流

- **查看列表**：点击"刷新列表"查看所有工作流及其状态
- **停止工作流**：输入工作流ID，点击"停止"
- **删除工作流**：输入工作流ID，点击"删除"（会先停止运行中的工作流）

## 工作流状态

- ⏳ **generating**：正在生成中
- ✅ **ready**：已生成，可以启动
- 🟢 **running**：正在运行
- ⏹️ **stopped**：已停止
- ❌ **error**：出现错误

## 架构说明

### 文件结构

```
web_interface/
├── __init__.py
├── workflow_manager.py    # 工作流管理器
├── web_app.py            # Gradio Web 应用
├── run_web.py            # 启动脚本
└── README.md             # 本文档
```

### 核心组件

1. **WorkflowManager**：管理工作流的生命周期
   - 创建工作流实例
   - 启动/停止工作流进程
   - 跟踪工作流状态

2. **WorkflowWebApp**：Gradio Web 应用
   - 集成 TaskPlanner 进行工作流生成
   - 提供用户界面
   - 管理工作流操作

## 注意事项

1. **Studio 必须先启动**：在启动工作流之前，确保 AgentScope Studio 正在运行
2. **工作流文件位置**：生成的工作流保存在 `workflow_workspace/generated_workflows/` 目录下
3. **端口冲突**：如果 7860 端口被占用，Gradio 会自动选择其他端口
4. **异步处理**：工作流生成是异步的，可能需要一些时间，请耐心等待

## 故障排除

### Web 界面无法启动

- 检查是否安装了 Gradio：`pip install gradio`
- 检查端口是否被占用

### 工作流启动失败

- 确保 AgentScope Studio 正在运行：`curl http://localhost:3000`
- 检查工作流文件是否存在
- 查看错误消息中的详细信息

### 导入错误

- 确保在 `workflow_automation` 目录下运行
- 检查 Python 路径配置

## 未来改进

- [ ] 实时工作流状态更新
- [ ] 工作流执行日志查看
- [ ] 工作流模板库
- [ ] 批量工作流操作
- [ ] 工作流版本管理

