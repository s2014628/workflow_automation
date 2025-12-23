# AgentScope Studio 使用指南

## 概述

AgentScope Studio 是 AgentScope 的原生 Web 界面，提供：
- 🌐 **可视化界面**：在浏览器中与 agents 交互
- 📊 **追踪和监控**：实时查看 agent 的执行状态和消息流
- 📁 **项目管理**：管理多个 workflow 项目和运行记录
- 🔍 **调试工具**：查看详细的执行日志和错误信息

## 启动 Studio

```bash
# 确保 Studio 已安装
npm install -g @agentscope/studio

# 启动 Studio（默认端口 3000）
as_studio
```

Studio 会在 `http://localhost:3000` 启动（默认端口是 3000，不是 8000）。

## 在生成的 Workflow 中使用 Studio

### 1. 代码要求

生成的 workflow 代码会自动包含 Studio 支持：

```python
import agentscope

# 连接到 AgentScope Studio（必须在创建 agents 之前调用）
agentscope.init(
    project="workflow_project",
    name="workflow_run",
    studio_url="http://localhost:3000"  # Studio URL (默认端口是 3000)
)

from agentscope.agent import UserAgent

user = UserAgent("User")

# 在 Studio 的 Web 界面中与 agents 交互
async def main():
    msg = None
    while True:
        msg = await user(msg)
        if msg.get_text_content() == "exit":
            break
        # ... 处理消息
```

### 2. 运行 Workflow

1. **确保 Studio 正在运行**：
   ```bash
   as_studio
   ```

2. **运行生成的 workflow**：
   ```bash
   cd workflow_workspace/generated_workflows/workflow_YYYYMMDD_HHMMSS
   python workflow_task3.py  # 默认使用 Studio
   # 或明确指定
   python workflow_task3.py --web studio
   ```

3. **在 Studio 中查看和交互**：
   - 打开浏览器访问 `http://localhost:3000`
   - 在 Studio 界面中可以看到运行的项目和 agents
   - 通过 Web 界面与 agents 进行交互

### 3. 命令行参数

生成的 workflow 支持以下参数：

```bash
# 使用 Studio（默认）
python workflow_task3.py
python workflow_task3.py --web studio

# 使用 Gradio（备选）
python workflow_task3.py --web gradio

# 使用 CLI 模式（不使用 Web 服务）
python workflow_task3.py --cli
```

## Studio 功能

### 项目管理
- 查看所有运行的项目
- 查看每个项目的运行历史
- 管理项目配置

### 实时监控
- 查看 agents 的实时状态
- 监控消息流和对话历史
- 查看执行日志

### 交互界面
- 通过 Web 界面输入消息
- 查看 agents 的响应
- 支持多轮对话

### 追踪和调试
- 查看详细的执行轨迹
- 查看错误信息和堆栈跟踪
- 分析性能指标

## 注意事项

1. **Studio 必须先启动**：在运行 workflow 代码之前，确保 Studio 正在运行
2. **端口配置**：默认使用 `http://localhost:3000`（注意：Studio 默认端口是 3000，不是 8000），如果 Studio 使用其他端口，需要修改 `studio_url`
3. **项目名称**：`project` 和 `name` 参数用于在 Studio 中标识不同的运行
4. **自动连接**：调用 `agentscope.init(studio_url=...)` 后，`UserAgent` 会自动使用 Studio 的 Web 界面

## 故障排除

### Studio 连接失败
- 检查 Studio 是否正在运行：`curl http://localhost:3000`
- 检查端口是否正确
- 查看 Studio 的日志输出

### UserAgent 没有使用 Studio 界面
- 确保在创建 `UserAgent` 之前调用了 `agentscope.init(studio_url=...)`
- 检查 `studio_url` 是否正确

### 消息没有显示在 Studio 中
- 确保 Studio 正在运行
- 检查网络连接
- 查看 Python 代码的错误日志

## 示例

完整的 workflow 示例请参考：
- `workflow_workspace/generated_workflows/workflow_20251118_203637/workflow_task3.py`

