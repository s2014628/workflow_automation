# -*- coding: utf-8 -*-
"""
Example usage of the Workflow Automation System.

This script demonstrates how to use the system programmatically.
"""
import asyncio
import os
from agentscope import init
from agentscope.model import OpenAIChatModel
from agentscope.formatter import OpenAIChatFormatter
from agentscope.memory import InMemoryMemory
from agentscope.tool import Toolkit
from agentscope.message import Msg

from agents.task_planner import TaskPlanner


async def example_basic_usage():
    """基本使用示例"""
    # Initialize
    init(project="workflow_demo", name="demo_run")
    
    # Create planner with OpenRouter
    planner = TaskPlanner(
        name="Demo-Planner",
        model=OpenAIChatModel(
            model_name="openai/gpt-4o",
            api_key=os.environ.get("OPENROUTER_API_KEY"),
            stream=True,
            client_args={
                "base_url": "https://openrouter.ai/api/v1",
                "default_headers": {
                    "HTTP-Referer": "https://github.com/agentscope-ai/agentscope",
                    "X-Title": "AgentScope Workflow Automation",
                },
            },
        ),
        formatter=OpenAIChatFormatter(),
        memory=InMemoryMemory(),
        toolkit=Toolkit(),
        agent_working_dir="./demo_workspace",
        planner_mode="enforced",
    )
    
    # User query
    user_query = "创建一个简单的多agent对话系统，包含两个agents互相问候"
    
    print(f"用户查询: {user_query}\n")
    
    # Process
    msg = Msg("user", user_query, "user")
    result = await planner(msg)
    
    print(f"\n结果: {result}")
    return result


async def example_with_workflow_execution():
    """包含执行workflow的完整示例"""
    init(project="workflow_demo", name="demo_run")
    
    planner = TaskPlanner(
        name="Demo-Planner",
        model=OpenAIChatModel(
            model_name="openai/gpt-4o",
            api_key=os.environ.get("OPENROUTER_API_KEY"),
            stream=True,
            client_args={
                "base_url": "https://openrouter.ai/api/v1",
                "default_headers": {
                    "HTTP-Referer": "https://github.com/agentscope-ai/agentscope",
                    "X-Title": "AgentScope Workflow Automation",
                },
            },
        ),
        formatter=OpenAIChatFormatter(),
        memory=InMemoryMemory(),
        toolkit=Toolkit(),
        agent_working_dir="./demo_workspace",
        planner_mode="enforced",
        max_iters=50,
    )
    
    # Step 1: 需求分析
    print("📋 Step 1: 需求分析...")
    query = "创建一个数据处理workflow，读取文件，清洗数据，生成报告"
    msg = Msg("user", query, "user")
    result = await planner(msg)
    
    # 系统会自动完成所有步骤
    print("\n✅ Workflow自动化完成！")
    print(f"生成的文件: {planner.planning_notebook.generated_files if planner.planning_notebook else 'N/A'}")


if __name__ == "__main__":
    # 确保设置了API Key
    if not os.environ.get("OPENROUTER_API_KEY"):
        print("请设置 OPENROUTER_API_KEY 环境变量")
        exit(1)
    
    # 运行示例
    asyncio.run(example_basic_usage())

