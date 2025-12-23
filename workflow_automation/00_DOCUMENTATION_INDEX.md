# 📚 文档索引

本文档提供了所有技术文档的索引和阅读顺序，帮助开发人员快速找到所需信息。

## 📖 文档阅读顺序

### 入门阶段（必读）

1. **[01_README.md](01_README.md)** - 项目总体介绍
   - 项目概述和功能特性
   - 系统架构概览
   - 快速开始指南
   - 核心组件说明

2. **[02_QUICKSTART.md](02_QUICKSTART.md)** - 5分钟快速上手
   - 环境安装
   - 配置API Key
   - 基本使用示例
   - 常见问题解答

3. **[03_START_GUIDE.md](03_START_GUIDE.md)** - 详细启动指南
   - AgentScope Studio 启动
   - Gradio Web 界面启动
   - 完整使用流程
   - 故障排除

### 架构理解（深入）

4. **[04_ARCHITECTURE.md](04_ARCHITECTURE.md)** - 系统架构详解
   - 整体架构设计
   - 模块详解
   - 执行流程
   - 技术实现细节
   - 设计模式

5. **[05_WORKFLOW_ARCHITECTURE.md](05_WORKFLOW_ARCHITECTURE.md)** - 工作流系统架构
   - Gradio Web 界面架构
   - AgentScope Studio 集成
   - 工作流状态流转
   - 使用场景

### 功能说明（参考）

6. **[06_PROJECT_SUMMARY.md](06_PROJECT_SUMMARY.md)** - 项目总结
   - 已完成功能列表
   - 关键技术亮点
   - 使用流程
   - 技术栈

7. **[07_IMPLEMENTATION_CHECKLIST.md](07_IMPLEMENTATION_CHECKLIST.md)** - 实现检查清单
   - 功能完成度
   - 代码统计
   - 质量检查
   - 下一步计划

8. **[08_IMPROVEMENTS.md](08_IMPROVEMENTS.md)** - 改进记录
   - 已实施的改进
   - 待实施的改进
   - 代码结构改进
   - 最佳实践

### 使用指南（实践）

9. **[09_WEB_INTERFACE_GUIDE.md](09_WEB_INTERFACE_GUIDE.md)** - Web界面使用指南
   - Web界面快速启动
   - 生成工作流
   - 管理工作流
   - 集成Studio

10. **[10_WEB_SERVICE_GUIDE.md](10_WEB_SERVICE_GUIDE.md)** - Web服务启动指南
    - npm权限问题解决
    - Studio vs Gradio对比
    - 推荐方案

11. **[11_STUDIO_USAGE.md](11_STUDIO_USAGE.md)** - Studio使用指南
    - Studio功能说明
    - 在Workflow中使用Studio
    - 项目管理
    - 实时监控

### 问题排查（故障排除）

12. **[12_BUGFIXES.md](12_BUGFIXES.md)** - Bug修复记录
    - Pydantic验证错误修复
    - TaskStatus字段修复
    - JSON解析错误修复
    - 测试验证

### API接口文档（开发集成）

13. **[13_API_DOCUMENTATION.md](13_API_DOCUMENTATION.md)** - API接口文档
    - 完整的RESTful API接口说明
    - 工作流生成和管理接口
    - 状态恢复和配置管理接口
    - 请求/响应示例
    - 错误码说明

## 🎯 按角色阅读建议

### 新开发者
1. 01_README.md → 02_QUICKSTART.md → 03_START_GUIDE.md
2. 04_ARCHITECTURE.md（了解架构）
3. 09_WEB_INTERFACE_GUIDE.md（开始使用）

### 架构师/技术负责人
1. 04_ARCHITECTURE.md（核心架构）
2. 05_WORKFLOW_ARCHITECTURE.md（工作流架构）
3. 06_PROJECT_SUMMARY.md（项目总结）
4. 07_IMPLEMENTATION_CHECKLIST.md（实现清单）

### 运维/部署人员
1. 03_START_GUIDE.md（启动指南）
2. 09_WEB_INTERFACE_GUIDE.md（Web界面）
3. 10_WEB_SERVICE_GUIDE.md（服务配置）
4. 12_BUGFIXES.md（问题排查）

### 功能开发者
1. 04_ARCHITECTURE.md（架构理解）
2. 08_IMPROVEMENTS.md（改进方向）
3. 07_IMPLEMENTATION_CHECKLIST.md（功能清单）

### API集成开发者
1. 13_API_DOCUMENTATION.md（API接口文档）
2. 04_ARCHITECTURE.md（系统架构）
3. 09_WEB_INTERFACE_GUIDE.md（Web界面参考）

## 📋 文档分类

### 核心文档
- 01_README.md
- 02_QUICKSTART.md
- 03_START_GUIDE.md

### 架构文档
- 04_ARCHITECTURE.md
- 05_WORKFLOW_ARCHITECTURE.md

### 功能文档
- 06_PROJECT_SUMMARY.md
- 07_IMPLEMENTATION_CHECKLIST.md
- 08_IMPROVEMENTS.md

### 使用指南
- 09_WEB_INTERFACE_GUIDE.md
- 10_WEB_SERVICE_GUIDE.md
- 11_STUDIO_USAGE.md

### 问题排查
- 12_BUGFIXES.md

### API接口
- 13_API_DOCUMENTATION.md

### 问题修复
- 14_WORKFLOW_GENERATION_FIX.md
- 15_WEB_APP_GUARANTEE.md
- 16_CODE_GENERATION_MODEL_CONFIG.md
- 17_CONFIG_IMPORT_FIX.md
- 18_INVALID_IMPORT_FIX.md
- 19_AUTO_FIX_MECHANISM.md
- 20_STRICT_CODE_TEMPLATE.md
- 21_CODE_GENERATOR_SYSTEM_PROMPT.md
- 22_TASK_DECOMPOSITION_FIX.md
- 23_GENERATE_RESPONSE_FIX.md
- 24_FILE_GENERATION_FIX.md
- 25_IMPORT_ERROR_FIX.md
- 26_MSG_ROLE_AND_IMPORT_ORDER_FIX.md

## 🔍 快速查找

### 我想...
- **快速开始使用** → 02_QUICKSTART.md
- **了解系统架构** → 04_ARCHITECTURE.md
- **启动Web界面** → 09_WEB_INTERFACE_GUIDE.md
- **使用Studio** → 11_STUDIO_USAGE.md
- **排查问题** → 12_BUGFIXES.md
- **了解功能完成度** → 07_IMPLEMENTATION_CHECKLIST.md
- **查看改进计划** → 08_IMPROVEMENTS.md
- **集成API接口** → 13_API_DOCUMENTATION.md

## 📝 文档更新记录

- 2025-11-19: 文档重新命名和整理，添加文档索引
- 2025-11-19: 添加API接口文档（13_API_DOCUMENTATION.md）
- 2025-11-19: 修复工作流生成问题，添加修复说明文档（14_WORKFLOW_GENERATION_FIX.md）
- 2025-11-19: 增强Web App工作流生成保证，添加验证机制（15_WEB_APP_GUARANTEE.md）
- 2025-11-19: 配置代码生成模型为 google/gemini-2.5-flash-lite-preview-09-2025（16_CODE_GENERATION_MODEL_CONFIG.md）
- 2025-11-19: 修复config导入问题，确保生成的工作流代码能正确导入API配置（17_CONFIG_IMPORT_FIX.md）
- 2025-11-19: 修复无效导入问题，禁止使用不存在的agentscope.cache模块（18_INVALID_IMPORT_FIX.md）
- 2025-11-19: 添加自动修复机制，自动修复代码中的常见问题（19_AUTO_FIX_MECHANISM.md）
- 2025-11-19: 创建严格代码模板和验证机制，确保生成的代码严格遵守AgentScope规范（20_STRICT_CODE_TEMPLATE.md）
- 2025-11-19: 优化代码生成Agent的System Prompt，强调其作为经验丰富的AgentScope开发者身份（21_CODE_GENERATOR_SYSTEM_PROMPT.md）
- 2025-11-19: 修复任务分解问题，明确说明必须提供包含tasks的workflow_plan（22_TASK_DECOMPOSITION_FIX.md）
- 2025-11-19: 修复generate_response工具使用错误，明确说明response参数必须是字符串（23_GENERATE_RESPONSE_FIX.md）
- 2025-11-19: 修复文件生成问题，确保TaskPlanner实际调用工具并验证文件写入（24_FILE_GENERATION_FIX.md）
- 2025-11-19: 修复OpenAIChatFormatter导入错误，改进自动修复逻辑和代码生成提示词（25_IMPORT_ERROR_FIX.md）
- 2025-11-19: 修复Msg role参数无效错误和config导入顺序错误，添加自动修复和验证机制（26_MSG_ROLE_AND_IMPORT_ORDER_FIX.md）

