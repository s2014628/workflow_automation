#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试脚本：验证workflow_automation系统是否能正常运行
"""
import sys
import asyncio
from pathlib import Path

# 添加当前目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from agentscope import init, logger
from agentscope.model import OpenAIChatModel
from agentscope.formatter import OpenAIChatFormatter
from agentscope.memory import InMemoryMemory
from agentscope.tool import Toolkit

from agents.task_planner import TaskPlanner
from config import (
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    DEFAULT_MODEL,
    WORKFLOW_WORKSPACE_DIR,
    WORKFLOW_STATES_DIR,
)
from planning_tools import AgentNode, WorkflowPlan, PlanningNotebook


async def test_system():
    """测试系统各个组件"""
    print("="*60)
    print("🧪 Workflow Automation System 测试")
    print("="*60)
    
    # 测试1: 配置导入
    print("\n[测试1] 配置导入...")
    try:
        assert OPENROUTER_API_KEY, "API Key未设置"
        assert OPENROUTER_BASE_URL, "Base URL未设置"
        assert DEFAULT_MODEL, "Model未设置"
        print(f"   ✅ API Key: {OPENROUTER_API_KEY[:20]}...")
        print(f"   ✅ Base URL: {OPENROUTER_BASE_URL}")
        print(f"   ✅ Model: {DEFAULT_MODEL}")
    except Exception as e:
        print(f"   ❌ 失败: {e}")
        return False
    
    # 测试2: 数据模型
    print("\n[测试2] 数据模型...")
    try:
        agent_node = AgentNode(
            agent_id="test_agent",
            name="TestAgent"
        )
        print(f"   ✅ AgentNode创建成功: {agent_node.agent_id}")
        
        notebook = PlanningNotebook()
        print(f"   ✅ PlanningNotebook创建成功")
    except Exception as e:
        print(f"   ❌ 失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # 测试3: 模型初始化
    print("\n[测试3] 模型初始化...")
    try:
        model = OpenAIChatModel(
            model_name=DEFAULT_MODEL,
            api_key=OPENROUTER_API_KEY,
            stream=False,
            client_args={
                "base_url": OPENROUTER_BASE_URL,
            }
        )
        print(f"   ✅ 模型初始化成功")
    except Exception as e:
        print(f"   ❌ 失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # 测试4: TaskPlanner初始化
    print("\n[测试4] TaskPlanner初始化...")
    try:
        import os
        from datetime import datetime
        
        agent_working_dir = os.path.join(
            os.path.dirname(__file__),
            WORKFLOW_WORKSPACE_DIR.lstrip("./"),
        )
        state_saving_dir = os.path.join(
            os.path.dirname(__file__),
            WORKFLOW_STATES_DIR.lstrip("./"),
            f"test-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        )
        os.makedirs(agent_working_dir, exist_ok=True)
        os.makedirs(state_saving_dir, exist_ok=True)
        
        planner_toolkit = Toolkit()
        planner = TaskPlanner(
            name="Test-Planner",
            model=model,
            formatter=OpenAIChatFormatter(),
            memory=InMemoryMemory(),
            toolkit=planner_toolkit,
            agent_working_dir=agent_working_dir,
            state_saving_dir=state_saving_dir,
            planner_mode="enforced",
            max_iters=10,
        )
        print(f"   ✅ TaskPlanner初始化成功")
    except Exception as e:
        print(f"   ❌ 失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # 测试5: AgentScope初始化
    print("\n[测试5] AgentScope初始化...")
    try:
        init(
            project="workflow_automation_test",
            name="test_system",
            logging_level="INFO",
        )
        print(f"   ✅ AgentScope初始化成功")
    except Exception as e:
        print(f"   ❌ 失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    print("\n" + "="*60)
    print("✅ 所有测试通过！系统可以正常运行。")
    print("="*60)
    return True


if __name__ == "__main__":
    success = asyncio.run(test_system())
    sys.exit(0 if success else 1)

