# 🚀 启动指南

## 快速启动（3步）

### 步骤 1: 启动 AgentScope Studio

打开第一个终端窗口：

```bash
# 确保在 agentscope 环境
conda activate agentscope

# 启动 Studio
as_studio
```

**等待输出**：Studio 会在 `http://localhost:3000` 启动

### 步骤 2: 启动 Gradio Web 界面

打开第二个终端窗口：

```bash
# 确保在 agentscope 环境
conda activate agentscope

# 进入 workflow_automation 目录
cd /home/ft/agentscope/workflow_automation

# 启动 Web 界面
python web_interface/run_web.py
```

**等待输出**：Web 界面会在 `http://localhost:7860` 启动

### 步骤 3: 使用系统

1. **打开浏览器**访问 `http://localhost:7860`
2. **生成工作流**：
   - 进入"生成工作流"标签页
   - 输入需求，例如："创建一个多Agent对话系统"
   - 点击"生成"按钮
3. **启动工作流**：
   - 进入"管理工作流"标签页
   - 点击"刷新列表"
   - 复制工作流ID
   - 输入ID，点击"启动"
4. **在 Studio 中交互**：
   - 打开新标签页访问 `http://localhost:3000`
   - 查看和交互生成的工作流

## 📋 详细步骤

### 1. 检查环境

```bash
# 检查 Python 环境
python --version  # 应该是 3.10+

# 检查是否在正确的环境
conda activate agentscope

# 检查依赖
pip list | grep gradio  # 应该看到 gradio
```

### 2. 启动 Studio（终端 1）

```bash
# 方法1: 如果已安装
as_studio

# 方法2: 如果未安装，先安装
npm install -g @agentscope/studio
as_studio
```

**验证 Studio 是否启动**：
```bash
curl http://localhost:3000
# 应该返回 HTML 内容
```

### 3. 启动 Web 界面（终端 2）

```bash
# 进入工作目录
cd /home/ft/agentscope/workflow_automation

# 启动 Web 界面
python web_interface/run_web.py
```

**或者使用完整路径**：
```bash
python /home/ft/agentscope/workflow_automation/web_interface/run_web.py
```

**验证 Web 界面是否启动**：
- 浏览器访问 `http://localhost:7860`
- 应该看到 Gradio 界面

### 4. 使用流程

#### 4.1 生成工作流

1. 在浏览器中打开 `http://localhost:7860`
2. 点击"生成工作流"标签页
3. 在输入框中输入需求，例如：
   ```
   创建一个多Agent对话系统，包含一个老师和两个学生讨论学习计划
   ```
4. 点击"生成"按钮或按 Enter
5. 等待系统生成（可能需要几分钟）
6. 系统会返回工作流ID，例如：`workflow_20251118_123456`

#### 4.2 启动工作流

1. 点击"管理工作流"标签页
2. 点击"刷新列表"按钮
3. 找到刚生成的工作流，复制其ID
4. 在"工作流ID"输入框中粘贴ID
5. 点击"启动"按钮
6. 等待启动成功提示

#### 4.3 在 Studio 中交互

1. 打开新浏览器标签页
2. 访问 `http://localhost:3000`
3. 在 Studio 界面中可以看到运行的工作流
4. 与 agents 进行交互

## 🔧 故障排除

### 问题1: Studio 无法启动

**错误**：`as_studio: command not found`

**解决**：
```bash
# 安装 Studio
npm install -g @agentscope/studio

# 如果权限问题，使用用户目录
mkdir -p ~/.npm-global
npm config set prefix '~/.npm-global'
echo 'export PATH=~/.npm-global/bin:$PATH' >> ~/.bashrc
source ~/.bashrc
npm install -g @agentscope/studio
as_studio
```

### 问题2: Web 界面无法启动

**错误**：`ModuleNotFoundError: No module named 'gradio'`

**解决**：
```bash
pip install gradio
```

### 问题3: 端口被占用

**错误**：`Address already in use`

**解决**：
- Studio (3000端口)：检查是否有其他 Studio 实例运行
- Gradio (7860端口)：Gradio 会自动选择其他端口，查看终端输出

### 问题4: 工作流启动失败

**错误**：`无法连接到 Studio`

**解决**：
1. 确保 Studio 正在运行：`curl http://localhost:3000`
2. 检查 Studio 端口是否为 3000
3. 查看工作流文件是否存在

### 问题5: 导入错误

**错误**：`ImportError: cannot import name 'WorkflowManager'`

**解决**：
```bash
# 确保在正确的目录
cd /home/ft/agentscope/workflow_automation

# 检查 Python 路径
python -c "import sys; print(sys.path)"
```

## 📝 完整示例

### 终端 1（Studio）

```bash
ft@server:~$ conda activate agentscope
(agentscope) ft@server:~$ as_studio

> @agentscope/studio@x.x.x start
> ...

Studio running on http://localhost:3000
```

### 终端 2（Web 界面）

```bash
ft@server:~$ conda activate agentscope
(agentscope) ft@server:~$ cd /home/ft/agentscope/workflow_automation
(agentscope) ft@server:~/agentscope/workflow_automation$ python web_interface/run_web.py

Running on local URL:  http://127.0.0.1:7860
```

### 浏览器

1. 打开 `http://localhost:7860` - Gradio 界面
2. 打开 `http://localhost:3000` - Studio 界面

## ✅ 验证清单

启动前检查：
- [ ] Python 3.10+ 已安装
- [ ] conda 环境已激活
- [ ] Gradio 已安装 (`pip install gradio`)
- [ ] Studio 已安装 (`npm install -g @agentscope/studio`)

启动后检查：
- [ ] Studio 运行在 `http://localhost:3000`
- [ ] Web 界面运行在 `http://localhost:7860`
- [ ] 两个服务都可以访问

## 💡 提示

1. **保持两个终端窗口打开**：一个运行 Studio，一个运行 Web 界面
2. **先启动 Studio**：Web 界面需要 Studio 才能启动工作流
3. **查看终端输出**：如果有错误，终端会显示详细信息
4. **检查端口**：确保 3000 和 7860 端口没有被占用

## 🎯 快速命令参考

```bash
# 启动 Studio
as_studio

# 启动 Web 界面
cd /home/ft/agentscope/workflow_automation
python web_interface/run_web.py

# 检查 Studio 是否运行
curl http://localhost:3000

# 检查端口占用
netstat -tlnp | grep -E ':(3000|7860)'
```

