# Web 服务启动指南

## 问题说明

如果遇到 npm 权限问题，有以下解决方案：

## 解决方案

### 方案1: 使用 sudo 安装（需要管理员权限）

```bash
sudo npm install -g @agentscope/studio
as_studio
```

### 方案2: 配置 npm 使用用户目录（推荐）

```bash
# 创建用户全局目录
mkdir -p ~/.npm-global

# 配置 npm 使用用户目录
npm config set prefix '~/.npm-global'

# 添加到 PATH（添加到 ~/.bashrc 或 ~/.zshrc）
echo 'export PATH=~/.npm-global/bin:$PATH' >> ~/.bashrc
source ~/.bashrc

# 重新安装
npm install -g @agentscope/studio
as_studio
```

### 方案3: 使用 Gradio（最简单，推荐）

如果不想处理 npm 权限问题，可以直接使用 Gradio：

```bash
# 安装 Gradio
pip install gradio

# 运行代码
python workflow_task3.py --web gradio
```

然后访问 `http://localhost:7860`

## 推荐方案

**对于 workflow_automation 系统，推荐使用 Gradio**，因为：
1. ✅ 不需要额外的 npm/node.js 环境
2. ✅ 安装简单：`pip install gradio`
3. ✅ 使用方便，直接运行 Python 代码即可
4. ✅ 功能足够满足大多数交互式工作流需求

## AgentScope Studio vs Gradio

| 特性 | AgentScope Studio | Gradio |
|------|------------------|--------|
| 安装方式 | npm (需要 Node.js) | pip (Python) |
| 权限要求 | 可能需要 sudo | 无需特殊权限 |
| 功能丰富度 | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| 易用性 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| 可视化追踪 | ✅ 支持 | ❌ 不支持 |
| 项目管理 | ✅ 支持 | ❌ 不支持 |
| 快速部署 | ⭐⭐ | ⭐⭐⭐⭐⭐ |

**建议**：
- 如果需要完整的可视化和追踪功能 → 使用 AgentScope Studio
- 如果只需要简单的 Web 界面 → 使用 Gradio（推荐）
