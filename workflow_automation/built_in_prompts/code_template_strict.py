# -*- coding: utf-8 -*-
"""
STRICT CODE TEMPLATE for AgentScope Workflow Generation

This template MUST be followed exactly when generating workflow code.
Every import, parameter, and structure is specified here.
"""

# ============================================================================
# SECTION 1: STANDARD IMPORTS (MUST BE IN THIS ORDER)
# ============================================================================
import sys
import os
from pathlib import Path

# ============================================================================
# SECTION 2: PROJECT ROOT PATH SETUP (MANDATORY)
# ============================================================================
# File structure: workflow_automation/workflow_workspace/generated_workflows/workflow_TIMESTAMP/file.py
# Must go up 4 levels: file.py -> workflow_TIMESTAMP -> generated_workflows -> workflow_workspace -> workflow_automation (root)
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

# ============================================================================
# SECTION 3: CONFIG IMPORT (MANDATORY)
# ============================================================================
try:
    from config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, DEFAULT_MODEL
except ImportError:
    # Fallback to environment variables
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
    DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "qwen/qwen3-32b")
    if not OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY not found! Please check config.py or set OPENROUTER_API_KEY environment variable.")

# ============================================================================
# SECTION 4: AGENTSCOPE IMPORTS (MUST USE EXACT PATHS)
# ============================================================================
# CRITICAL: Each import must be on a separate line with the exact path shown below
from agentscope import init  # Required for AgentScope Studio connection
from agentscope.agent import ReActAgent, UserAgent  # UserAgent is required for interactive conversation
from agentscope.model import OpenAIChatModel
from agentscope.formatter import OpenAIChatFormatter
from agentscope.memory import InMemoryMemory
from agentscope.message import Msg

# Optional imports (only if needed):
# from agentscope.pipeline import MsgHub, sequential_pipeline, fanout_pipeline
# from agentscope.tool import Toolkit

# ============================================================================
# SECTION 5: MODEL CREATION (MANDATORY STRUCTURE)
# ============================================================================
# CRITICAL: OpenAIChatModel MUST have these exact parameters
model = OpenAIChatModel(
    model_name=DEFAULT_MODEL,  # From config, NEVER hardcode
    api_key=OPENROUTER_API_KEY,  # From config, NEVER hardcode
    stream=False,  # MANDATORY: Must be False for OpenRouter
    client_args={
        "base_url": OPENROUTER_BASE_URL,  # From config
        "default_headers": {
            "HTTP-Referer": "https://github.com/agentscope-ai/agentscope",
            "X-Title": "AgentScope Workflow",  # Can customize
        },
        "timeout": 300.0,  # Recommended: 300 seconds
        "max_retries": 3,  # Recommended: 3 retries
    }
)

# ============================================================================
# SECTION 6: AGENTSCOPE STUDIO INITIALIZATION (MANDATORY FOR WEB INTERACTION)
# ============================================================================
# Initialize AgentScope Studio connection (MUST be called before creating agents)
# This enables web-based interaction in AgentScope Studio
# UserAgent will automatically use Studio's web interface after init()
init(
    project="workflow_project",  # Customize project name as needed
    name="workflow_run",  # Customize run name as needed
    studio_url="http://localhost:3000"  # Studio URL (default port is 3000)
)

# ============================================================================
# SECTION 7: AGENT CREATION (MANDATORY STRUCTURE)
# ============================================================================
# CRITICAL: ReActAgent MUST have these exact parameters (all required)
agent = ReActAgent(
    name="AgentName",  # Customize as needed
    sys_prompt="Your system prompt here",  # Customize as needed
    model=model,  # MANDATORY: Use the model created above
    formatter=OpenAIChatFormatter(),  # MANDATORY: Must create new instance
    memory=InMemoryMemory(),  # MANDATORY: Must create new instance
)

# ============================================================================
# SECTION 8: MAIN FUNCTION (MANDATORY STRUCTURE - INTERACTIVE CONVERSATION)
# ============================================================================
async def main():
    """Main function for the workflow with interactive conversation."""
    # Create UserAgent for user input
    user = UserAgent("User")
    
    # Interactive conversation loop
    print("\n工作流已启动，请在AgentScope Studio中与agent交互（输入'退出'或'exit'结束对话）\n")
    
    while True:
        # Get user input
        user_msg = await user()
        
        # Check for exit command
        user_input = user_msg.get_text_content().strip()
        if user_input.lower() in ['退出', 'exit', 'quit', 'q']:
            print("\n对话已结束，再见！")
            break
        
        # Process with agent
        response = await agent(user_msg)
        
        # Print agent response
        print(f"\n{response.get_text_content()}\n")
        print("-" * 60)

# ============================================================================
# SECTION 9: ENTRY POINT (MANDATORY)
# ============================================================================
if __name__ == "__main__":
    import asyncio
    asyncio.run(main())

# ============================================================================
# FORBIDDEN IMPORTS (NEVER USE THESE):
# ============================================================================
# ❌ from agentscope.model import OpenAIChatFormatter  # WRONG! Formatter is in agentscope.formatter
# ❌ from agentscope.cache import disable_generic_caches  # WRONG! This module doesn't exist
# ❌ from agentscope.agents import ReActAgent  # WRONG! Should be agentscope.agent (singular)
# ❌ from agentscope.models import OpenAIChatModel  # WRONG! Should be agentscope.model (singular)

# ============================================================================
# FORBIDDEN PATTERNS (NEVER USE THESE):
# ============================================================================
# ❌ agent.run(msg)  # WRONG! Use await agent(msg) instead
# ❌ agent.process(msg)  # WRONG! Use await agent(msg) instead
# ❌ disable_generic_caches()  # WRONG! This function doesn't exist
# ❌ api_key="hardcoded_key"  # WRONG! Always use OPENROUTER_API_KEY from config
# ❌ model_name="hardcoded_model"  # WRONG! Always use DEFAULT_MODEL from config

