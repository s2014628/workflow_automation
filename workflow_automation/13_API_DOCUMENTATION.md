# API 接口文档

本文档详细说明了 Workflow Automation System 的所有 API 接口，供开发人员集成使用。

## 📋 目录

- [基础信息](#基础信息)
- [认证方式](#认证方式)
- [通用响应格式](#通用响应格式)
- [工作流生成接口](#工作流生成接口)
- [工作流管理接口](#工作流管理接口)
- [工作流状态接口](#工作流状态接口)
- [状态恢复接口](#状态恢复接口)
- [配置管理接口](#配置管理接口)
- [错误码说明](#错误码说明)

---

## 基础信息

### 基础URL

```
http://localhost:7860/api/v1
```

### 协议

- HTTP/1.1
- 支持 JSON 格式数据交换

### 字符编码

- 请求和响应均使用 UTF-8 编码

---

## 认证方式

当前版本暂不需要认证，后续版本可能添加 API Key 认证。

---

## 通用响应格式

### 成功响应

```json
{
  "code": 200,
  "message": "success",
  "data": {
    // 具体数据
  },
  "timestamp": "2025-11-19T10:30:00Z"
}
```

### 错误响应

```json
{
  "code": 400,
  "message": "错误描述",
  "error": {
    "type": "ValidationError",
    "details": "详细错误信息"
  },
  "timestamp": "2025-11-19T10:30:00Z"
}
```

---

## 工作流生成接口

### 1. 生成工作流

根据用户需求生成新的工作流代码。

**接口地址**: `POST /workflows/generate`

**功能说明**: 
- 接收用户自然语言描述的需求
- 使用 TaskPlanner 分析需求并生成工作流代码
- 返回生成的工作流ID和状态

**请求参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| requirement | string | 是 | 用户需求描述（自然语言） |
| model | string | 否 | 使用的模型名称，默认使用配置中的模型 |
| api_key | string | 否 | API密钥，默认使用配置中的密钥 |
| max_iters | integer | 否 | 最大迭代次数，默认100 |

**请求示例**:

```json
{
  "requirement": "创建一个多Agent对话系统，包含一个老师和两个学生讨论学习计划",
  "model": "openai/gpt-4o",
  "max_iters": 100
}
```

**响应示例**:

```json
{
  "code": 200,
  "message": "工作流生成成功",
  "data": {
    "workflow_id": "workflow_20251119_103000",
    "name": "Workflow_1",
    "description": "创建一个多Agent对话系统，包含一个老师和两个学生讨论学习计划",
    "status": "ready",
    "workflow_dir": "/path/to/workflow_workspace/generated_workflows/workflow_20251119_103000",
    "created_at": "2025-11-19T10:30:00Z",
    "tasks": [
      {
        "task_id": "task_1",
        "description": "创建TeacherAgent",
        "status": "completed",
        "workflow_file": "workflow_task1.py"
      }
    ],
    "response_text": "工作流已生成！包含以下任务：..."
  },
  "timestamp": "2025-11-19T10:30:00Z"
}
```

**错误响应**:

```json
{
  "code": 500,
  "message": "工作流生成失败",
  "error": {
    "type": "GenerationError",
    "details": "API调用超时，请稍后重试"
  },
  "timestamp": "2025-11-19T10:30:00Z"
}
```

**状态码说明**:
- `200`: 生成成功
- `400`: 请求参数错误
- `500`: 服务器内部错误

---

### 2. 继续对话修改工作流

基于已有工作流继续对话，修改或完善工作流。

**接口地址**: `POST /workflows/{workflow_id}/continue`

**功能说明**:
- 在已有工作流基础上继续对话
- 支持修改、完善或扩展工作流
- 保持对话上下文

**路径参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| workflow_id | string | 是 | 工作流ID |

**请求参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| message | string | 是 | 用户消息/需求 |
| load_state | boolean | 否 | 是否从状态恢复，默认true |

**请求示例**:

```json
{
  "message": "这个工作流需要添加一个评估agent来评估学习计划的质量",
  "load_state": true
}
```

**响应示例**:

```json
{
  "code": 200,
  "message": "工作流修改成功",
  "data": {
    "workflow_id": "workflow_20251119_103000",
    "status": "ready",
    "response_text": "已添加评估agent，工作流已更新...",
    "updated_tasks": [
      {
        "task_id": "task_4",
        "description": "创建EvaluationAgent",
        "status": "completed"
      }
    ]
  },
  "timestamp": "2025-11-19T10:30:00Z"
}
```

---

## 工作流管理接口

### 3. 获取工作流列表

获取所有工作流的列表信息。

**接口地址**: `GET /workflows`

**功能说明**:
- 返回所有已创建的工作流
- 包含工作流的基本信息和状态

**查询参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| status | string | 否 | 按状态筛选：generating, ready, running, stopped, error |
| page | integer | 否 | 页码，默认1 |
| page_size | integer | 否 | 每页数量，默认20 |

**请求示例**:

```
GET /workflows?status=ready&page=1&page_size=10
```

**响应示例**:

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "total": 5,
    "page": 1,
    "page_size": 10,
    "workflows": [
      {
        "workflow_id": "workflow_20251119_103000",
        "name": "Workflow_1",
        "description": "创建一个多Agent对话系统...",
        "status": "ready",
        "created_at": "2025-11-19T10:30:00Z",
        "started_at": null,
        "stopped_at": null,
        "studio_url": null,
        "process_pid": null
      },
      {
        "workflow_id": "workflow_20251119_104500",
        "name": "Workflow_2",
        "description": "数据处理pipeline...",
        "status": "running",
        "created_at": "2025-11-19T10:45:00Z",
        "started_at": "2025-11-19T10:46:00Z",
        "stopped_at": null,
        "studio_url": "http://localhost:3000",
        "process_pid": 12345
      }
    ]
  },
  "timestamp": "2025-11-19T10:50:00Z"
}
```

---

### 4. 获取工作流详情

获取指定工作流的详细信息。

**接口地址**: `GET /workflows/{workflow_id}`

**功能说明**:
- 返回指定工作流的完整信息
- 包括任务列表、执行结果、文件路径等

**路径参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| workflow_id | string | 是 | 工作流ID |

**响应示例**:

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "workflow_id": "workflow_20251119_103000",
    "name": "Workflow_1",
    "description": "创建一个多Agent对话系统，包含一个老师和两个学生讨论学习计划",
    "status": "ready",
    "workflow_dir": "/path/to/workflow_workspace/generated_workflows/workflow_20251119_103000",
    "created_at": "2025-11-19T10:30:00Z",
    "started_at": null,
    "stopped_at": null,
    "studio_url": null,
    "error_message": null,
    "process_pid": null,
    "tasks": [
      {
        "task_id": "task_1",
        "description": "创建TeacherAgent",
        "status": "completed",
        "workflow_file": "workflow_task1.py",
        "execution_result": {
          "success": true,
          "output": "TeacherAgent created successfully"
        }
      },
      {
        "task_id": "task_2",
        "description": "创建Student1Agent和Student2Agent",
        "status": "completed",
        "workflow_file": "workflow_task2.py"
      },
      {
        "task_id": "task_3",
        "description": "实现对话流程",
        "status": "completed",
        "workflow_file": "workflow_task3.py"
      }
    ],
    "files": [
      "workflow_task1.py",
      "workflow_task2.py",
      "workflow_task3.py",
      "run_workflow.py",
      "README.md"
    ]
  },
  "timestamp": "2025-11-19T10:50:00Z"
}
```

**错误响应**:

```json
{
  "code": 404,
  "message": "工作流不存在",
  "error": {
    "type": "NotFoundError",
    "details": "Workflow workflow_20251119_103000 not found"
  },
  "timestamp": "2025-11-19T10:50:00Z"
}
```

---

### 5. 启动工作流

启动指定的工作流，在 AgentScope Studio 中运行。

**接口地址**: `POST /workflows/{workflow_id}/start`

**功能说明**:
- 启动工作流进程
- 连接到 AgentScope Studio
- 返回 Studio URL 和进程信息

**路径参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| workflow_id | string | 是 | 工作流ID |

**请求参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| studio_url | string | 否 | Studio URL，默认 http://localhost:3000 |

**请求示例**:

```json
{
  "studio_url": "http://localhost:3000"
}
```

**响应示例**:

```json
{
  "code": 200,
  "message": "工作流启动成功",
  "data": {
    "workflow_id": "workflow_20251119_103000",
    "status": "running",
    "studio_url": "http://localhost:3000",
    "process_pid": 12345,
    "started_at": "2025-11-19T10:55:00Z",
    "message": "工作流已在 AgentScope Studio 中启动，请访问 http://localhost:3000 查看"
  },
  "timestamp": "2025-11-19T10:55:00Z"
}
```

**错误响应**:

```json
{
  "code": 400,
  "message": "工作流启动失败",
  "error": {
    "type": "StartError",
    "details": "工作流文件不存在或工作流已在运行中"
  },
  "timestamp": "2025-11-19T10:55:00Z"
}
```

---

### 6. 停止工作流

停止正在运行的工作流。

**接口地址**: `POST /workflows/{workflow_id}/stop`

**功能说明**:
- 停止工作流进程
- 更新工作流状态为 stopped

**路径参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| workflow_id | string | 是 | 工作流ID |

**响应示例**:

```json
{
  "code": 200,
  "message": "工作流已停止",
  "data": {
    "workflow_id": "workflow_20251119_103000",
    "status": "stopped",
    "stopped_at": "2025-11-19T11:00:00Z"
  },
  "timestamp": "2025-11-19T11:00:00Z"
}
```

**错误响应**:

```json
{
  "code": 400,
  "message": "停止工作流失败",
  "error": {
    "type": "StopError",
    "details": "工作流未在运行中"
  },
  "timestamp": "2025-11-19T11:00:00Z"
}
```

---

### 7. 删除工作流

删除指定的工作流。

**接口地址**: `DELETE /workflows/{workflow_id}`

**功能说明**:
- 删除工作流记录
- 如果工作流正在运行，会先停止再删除
- 注意：不会删除工作流文件，仅删除管理记录

**路径参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| workflow_id | string | 是 | 工作流ID |

**请求参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| delete_files | boolean | 否 | 是否同时删除工作流文件，默认false |

**响应示例**:

```json
{
  "code": 200,
  "message": "工作流已删除",
  "data": {
    "workflow_id": "workflow_20251119_103000",
    "files_deleted": false
  },
  "timestamp": "2025-11-19T11:05:00Z"
}
```

---

## 工作流状态接口

### 8. 获取工作流状态

实时查询工作流的状态信息。

**接口地址**: `GET /workflows/{workflow_id}/status`

**功能说明**:
- 返回工作流的当前状态
- 检查进程是否仍在运行
- 返回详细的运行信息

**路径参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| workflow_id | string | 是 | 工作流ID |

**响应示例**:

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "workflow_id": "workflow_20251119_103000",
    "status": "running",
    "process_pid": 12345,
    "is_alive": true,
    "started_at": "2025-11-19T10:55:00Z",
    "uptime_seconds": 300,
    "studio_url": "http://localhost:3000",
    "last_check": "2025-11-19T11:00:00Z"
  },
  "timestamp": "2025-11-19T11:00:00Z"
}
```

**状态值说明**:
- `generating`: 正在生成中
- `ready`: 已生成，可以启动
- `running`: 正在运行
- `stopped`: 已停止
- `error`: 发生错误

---

### 9. 获取工作流日志

获取工作流的执行日志。

**接口地址**: `GET /workflows/{workflow_id}/logs`

**功能说明**:
- 返回工作流的执行日志
- 支持分页和筛选

**路径参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| workflow_id | string | 是 | 工作流ID |

**查询参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| level | string | 否 | 日志级别：INFO, DEBUG, WARNING, ERROR |
| limit | integer | 否 | 返回条数，默认100 |
| offset | integer | 否 | 偏移量，默认0 |

**响应示例**:

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "workflow_id": "workflow_20251119_103000",
    "total": 150,
    "logs": [
      {
        "timestamp": "2025-11-19T10:55:00Z",
        "level": "INFO",
        "message": "Workflow started with PID 12345"
      },
      {
        "timestamp": "2025-11-19T10:55:05Z",
        "level": "INFO",
        "message": "Connected to AgentScope Studio"
      },
      {
        "timestamp": "2025-11-19T10:56:00Z",
        "level": "INFO",
        "message": "TeacherAgent initialized"
      }
    ]
  },
  "timestamp": "2025-11-19T11:00:00Z"
}
```

---

## 状态恢复接口

### 10. 获取状态文件列表

获取可用的状态文件列表，用于恢复工作流。

**接口地址**: `GET /states`

**功能说明**:
- 返回所有可用的状态文件
- 包含状态文件的元信息

**查询参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| workflow_id | string | 否 | 按工作流ID筛选 |
| run_id | string | 否 | 按运行ID筛选 |

**响应示例**:

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "states": [
      {
        "state_file": "/path/to/workflow_states/run-20251119103000/state-reasoning-20251119103005.json",
        "workflow_id": "workflow_20251119_103000",
        "run_id": "run-20251119103000",
        "created_at": "2025-11-19T10:30:05Z",
        "type": "reasoning",
        "size_bytes": 10240
      },
      {
        "state_file": "/path/to/workflow_states/run-20251119103000/final_state_20251119103500.json",
        "workflow_id": "workflow_20251119_103000",
        "run_id": "run-20251119103000",
        "created_at": "2025-11-19T10:35:00Z",
        "type": "final",
        "size_bytes": 15360
      }
    ]
  },
  "timestamp": "2025-11-19T11:00:00Z"
}
```

---

### 11. 从状态恢复工作流

从保存的状态文件恢复工作流。

**接口地址**: `POST /workflows/restore`

**功能说明**:
- 从状态文件恢复工作流
- 继续之前的工作流生成或执行

**请求参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| state_file | string | 是 | 状态文件路径 |
| continue_message | string | 否 | 继续对话的消息 |

**请求示例**:

```json
{
  "state_file": "/path/to/workflow_states/run-20251119103000/final_state_20251119103500.json",
  "continue_message": "请继续完成剩余的任务"
}
```

**响应示例**:

```json
{
  "code": 200,
  "message": "状态恢复成功",
  "data": {
    "workflow_id": "workflow_20251119_103000",
    "status": "ready",
    "restored_at": "2025-11-19T11:10:00Z",
    "tasks_remaining": 2
  },
  "timestamp": "2025-11-19T11:10:00Z"
}
```

---

## 配置管理接口

### 12. 获取系统配置

获取当前系统的配置信息。

**接口地址**: `GET /config`

**功能说明**:
- 返回系统配置信息
- 包括模型配置、路径配置等

**响应示例**:

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "model": {
      "default_model": "openai/gpt-4o",
      "api_base_url": "https://openrouter.ai/api/v1",
      "timeout": 300,
      "max_retries": 3
    },
    "paths": {
      "workflow_workspace_dir": "./workflow_workspace",
      "workflow_states_dir": "./workflow_states",
      "logs_dir": "./logs"
    },
    "studio": {
      "default_url": "http://localhost:3000"
    }
  },
  "timestamp": "2025-11-19T11:00:00Z"
}
```

---

### 13. 更新系统配置

更新系统配置（部分配置）。

**接口地址**: `PUT /config`

**功能说明**:
- 更新系统配置
- 仅更新提供的字段

**请求参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| model | object | 否 | 模型配置 |
| paths | object | 否 | 路径配置 |
| studio | object | 否 | Studio配置 |

**请求示例**:

```json
{
  "model": {
    "default_model": "anthropic/claude-3.5-sonnet",
    "timeout": 600
  },
  "studio": {
    "default_url": "http://localhost:3000"
  }
}
```

**响应示例**:

```json
{
  "code": 200,
  "message": "配置更新成功",
  "data": {
    "updated_fields": ["model.default_model", "model.timeout", "studio.default_url"]
  },
  "timestamp": "2025-11-19T11:00:00Z"
}
```

---

## 工作流文件接口

### 14. 获取工作流文件列表

获取指定工作流的所有文件列表。

**接口地址**: `GET /workflows/{workflow_id}/files`

**功能说明**:
- 返回工作流目录下的所有文件
- 包含文件类型、大小等信息

**路径参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| workflow_id | string | 是 | 工作流ID |

**响应示例**:

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "workflow_id": "workflow_20251119_103000",
    "workflow_dir": "/path/to/workflow_workspace/generated_workflows/workflow_20251119_103000",
    "files": [
      {
        "name": "workflow_task1.py",
        "type": "python",
        "size_bytes": 2048,
        "modified_at": "2025-11-19T10:30:00Z"
      },
      {
        "name": "workflow_task2.py",
        "type": "python",
        "size_bytes": 3072,
        "modified_at": "2025-11-19T10:31:00Z"
      },
      {
        "name": "run_workflow.py",
        "type": "python",
        "size_bytes": 4096,
        "modified_at": "2025-11-19T10:32:00Z"
      },
      {
        "name": "README.md",
        "type": "markdown",
        "size_bytes": 1024,
        "modified_at": "2025-11-19T10:33:00Z"
      }
    ]
  },
  "timestamp": "2025-11-19T11:00:00Z"
}
```

---

### 15. 获取工作流文件内容

获取指定工作流文件的内容。

**接口地址**: `GET /workflows/{workflow_id}/files/{filename}`

**功能说明**:
- 返回指定文件的内容
- 支持代码高亮格式

**路径参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| workflow_id | string | 是 | 工作流ID |
| filename | string | 是 | 文件名 |

**查询参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| format | string | 否 | 返回格式：text（默认）, json |

**响应示例**:

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "workflow_id": "workflow_20251119_103000",
    "filename": "workflow_task1.py",
    "content": "import agentscope\nfrom agentscope.agent import ...",
    "size_bytes": 2048,
    "line_count": 50
  },
  "timestamp": "2025-11-19T11:00:00Z"
}
```

---

## 错误码说明

### HTTP 状态码

| 状态码 | 说明 |
|--------|------|
| 200 | 请求成功 |
| 400 | 请求参数错误 |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

### 业务错误码

| 错误码 | 说明 | 解决方案 |
|--------|------|----------|
| 1001 | 工作流ID不存在 | 检查工作流ID是否正确 |
| 1002 | 工作流正在生成中 | 等待生成完成后再操作 |
| 1003 | 工作流已在运行中 | 先停止工作流再操作 |
| 1004 | 工作流文件不存在 | 检查工作流目录 |
| 1005 | 状态文件不存在 | 检查状态文件路径 |
| 2001 | API调用超时 | 增加超时时间或重试 |
| 2002 | 模型调用失败 | 检查API密钥和网络连接 |
| 2003 | 代码生成失败 | 检查需求描述是否清晰 |
| 3001 | Studio连接失败 | 确保Studio正在运行 |
| 3002 | 进程启动失败 | 检查Python环境和依赖 |

---

## 使用示例

### Python 示例

```python
import requests

BASE_URL = "http://localhost:7860/api/v1"

# 1. 生成工作流
response = requests.post(
    f"{BASE_URL}/workflows/generate",
    json={
        "requirement": "创建一个多Agent对话系统",
        "model": "openai/gpt-4o"
    }
)
workflow = response.json()["data"]
workflow_id = workflow["workflow_id"]

# 2. 获取工作流列表
response = requests.get(f"{BASE_URL}/workflows")
workflows = response.json()["data"]["workflows"]

# 3. 启动工作流
response = requests.post(
    f"{BASE_URL}/workflows/{workflow_id}/start",
    json={"studio_url": "http://localhost:3000"}
)

# 4. 查询状态
response = requests.get(f"{BASE_URL}/workflows/{workflow_id}/status")
status = response.json()["data"]

# 5. 停止工作流
response = requests.post(f"{BASE_URL}/workflows/{workflow_id}/stop")
```

### cURL 示例

```bash
# 生成工作流
curl -X POST http://localhost:7860/api/v1/workflows/generate \
  -H "Content-Type: application/json" \
  -d '{
    "requirement": "创建一个多Agent对话系统",
    "model": "openai/gpt-4o"
  }'

# 获取工作流列表
curl http://localhost:7860/api/v1/workflows

# 启动工作流
curl -X POST http://localhost:7860/api/v1/workflows/workflow_20251119_103000/start \
  -H "Content-Type: application/json" \
  -d '{"studio_url": "http://localhost:3000"}'

# 查询状态
curl http://localhost:7860/api/v1/workflows/workflow_20251119_103000/status

# 停止工作流
curl -X POST http://localhost:7860/api/v1/workflows/workflow_20251119_103000/stop
```

---

## 注意事项

1. **异步操作**: 工作流生成是异步操作，可能需要几分钟时间，建议使用轮询方式查询状态。

2. **状态管理**: 工作流状态会实时更新，建议定期查询状态以获取最新信息。

3. **文件路径**: 所有文件路径都是服务器端的绝对路径，客户端无法直接访问。

4. **Studio连接**: 启动工作流前，确保 AgentScope Studio 正在运行。

5. **资源清理**: 删除工作流时，默认不会删除文件，如需删除文件请设置 `delete_files=true`。

6. **错误处理**: 所有接口都可能返回错误，客户端应妥善处理错误响应。

---

## 版本历史

- **v1.0.0** (2025-11-19): 初始版本，包含所有基础接口

---

## 联系方式

如有问题或建议，请联系开发团队。


---

## 审阅者注记 (Reviewer's Notes)

**总体评价**: 这是一份非常出色和专业的API文档。结构清晰、内容全面、示例详尽，遵循了良好的REST设计实践。以下是一些旨在使其更完美的建议。

### 1. 认证 (Authentication)
目前文档提到“暂不需要认证”，这在开发阶段是合理的。但对于生产环境，认证是必不可少的。

**建议**:
在“认证方式”部分可以补充一个未来的计划。例如：
> “未来版本将支持基于 Token 的认证。客户端需要在每个请求的 HTTP Header 中提供一个 `Authorization` 字段，值为 `Bearer <YOUR_API_KEY>`。”

这样做可以为将来的 API 使用者提供清晰的预期。

### 2. 关于 `POST /workflows/generate` 接口
该接口用于创建新资源（工作流），目前的规范是返回 `200 OK`。

**建议**:
更符合 RESTful 规范的做法是返回 `201 Created` 状态码，并在响应的 `Location` Header 中提供新创建资源的URL。
- **状态码**: `201`
- **响应头**: `Location: /api/v1/workflows/workflow_20251119_103000`

这为客户端提供了新资源的直接访问路径。当然，返回 `200` 也是完全可以接受的。

### 3. 关于 `DELETE /workflows/{workflow_id}` 接口
接口中包含 `delete_files` 参数，这是一个高风险操作。

**建议**:
在文档中用更醒目的方式强调这一点。
> **警告**: `delete_files=true` 将会永久删除服务器上的工作流源文件，这是一个不可逆的操作，请务必谨慎使用。建议在调用前进行二次确认。

### 4. 关于 `POST /workflows/{workflow_id}/start` 接口
此接口在请求体中接收 `studio_url` 参数。

**建议**:
通常，像 `studio_url` 这样的配置属于环境配置，而不是每次启动时都变化的参数。可以考虑将其作为一项全局配置（通过 `/config` 接口设置），而不是在 `start` 时传入。
- **优点**: 简化客户端调用，保持配置的统一管理。
- **当前方式的优点**: 灵活性高，允许同一个系统连接到不同的 Studio 实例。

这取决于你的设计取舍，目前的实现方式也是合理的，只是提出一个可供考虑的替代方案。

### 5. HATEOAS (作为超媒体引擎的应用状态)
这是一个高级建议，可以让你的API更具自描述性。

**建议**:
可以在响应中加入 `_links` 字段，来告诉客户端下一步可以执行哪些操作。例如，在 `GET /workflows/{workflow_id}` 的响应中：
```json
"data": {
  "workflow_id": "workflow_20251119_103000",
  "status": "ready",
  // ... 其他字段
  "_links": {
    "self": { "href": "/api/v1/workflows/workflow_20251119_103000" },
    "start": { "href": "/api/v1/workflows/workflow_20251119_103000/start", "method": "POST" },
    "stop": { "href": "/api/v1/workflows/workflow_20251119_103000/stop", "method": "POST" },
    "delete": { "href": "/api/v1/workflows/workflow_20251119_103000", "method": "DELETE" }
  }
}
```
客户端可以根据 `status` 和 `_links` 动态地展示可用的操作按钮，而不是将操作URL硬编码在前端。

再次强调，你现有的文档质量已经非常高了。这些只是锦上添花的建议。

