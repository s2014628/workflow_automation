# -*- coding: utf-8 -*-
"""
Main entry point for Workflow Automation System.

This system allows users to describe their workflow needs in natural language,
and automatically generates, reviews, and executes AgentScope workflow code.
"""
import asyncio
import os
import json
import argparse
from datetime import datetime

from agentscope import init, logger
from agentscope.agent import UserAgent
from agentscope.model import OpenAIChatModel
from agentscope.formatter import OpenAIChatFormatter
from agentscope.memory import InMemoryMemory
from agentscope.tool import Toolkit

# Monkey patch to fix empty tool_call arguments issue with OpenRouter
# OpenRouter sometimes returns empty string for tool_call.function.arguments,
# which causes JSON parsing errors. This patch fixes it by replacing empty
# strings with "{}" before parsing.
import agentscope.model._openai_model as openai_model_module

_original_parse_openai_completion_response = (
    openai_model_module.OpenAIChatModel._parse_openai_completion_response
)

def _patched_parse_openai_completion_response(
    self, start_datetime, response, structured_model=None
):
    """Patched version that handles empty tool_call arguments from OpenRouter"""
    # Fix empty arguments before parsing
    if response.choices:
        choice = response.choices[0]
        if hasattr(choice, 'message') and hasattr(choice.message, 'tool_calls'):
            if choice.message.tool_calls:
                for tool_call in choice.message.tool_calls:
                    if (
                        hasattr(tool_call, 'function')
                        and hasattr(tool_call.function, 'arguments')
                    ):
                        args = tool_call.function.arguments
                        # Replace empty string or None with "{}"
                        if not args or (isinstance(args, str) and args.strip() == ""):
                            tool_call.function.arguments = "{}"
    
    # Call original method
    return _original_parse_openai_completion_response(
        self, start_datetime, response, structured_model
    )

openai_model_module.OpenAIChatModel._parse_openai_completion_response = (
    _patched_parse_openai_completion_response
)

import sys
from pathlib import Path

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))
from agents.task_planner import TaskPlanner
from config import (
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    DEFAULT_MODEL,
    WORKFLOW_WORKSPACE_DIR,
    WORKFLOW_STATES_DIR,
)


async def main() -> None:
    """The main entry point for the Workflow Automation System."""
    logger.setLevel("INFO")
    time_str = datetime.now().strftime("%Y%m%d%H%M%S")
    
    # Initialize AgentScope
    init(
        project="workflow_automation",
        name=f"workflow_system_{time_str}",
        logging_level="INFO",
    )
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description="Workflow Automation System using AgentScope"
    )
    parser.add_argument(
        "--load_state",
        type=str,
        help="Load state from a previous session",
    )
    parser.add_argument(
        "--api_key",
        type=str,
        default=OPENROUTER_API_KEY,
        help=f"OpenRouter API key (default: from config.py or env var)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=DEFAULT_MODEL,
        help=f"Model name to use (default: {DEFAULT_MODEL})",
    )
    args = parser.parse_args()
    
    # Use API key from args, config, or environment
    api_key = args.api_key or OPENROUTER_API_KEY
    if not api_key:
        raise ValueError(
            "Please provide OPENROUTER_API_KEY via config.py, "
            "environment variable, or --api_key argument"
        )
    
    # Create working directories
    agent_working_dir = os.path.join(
        os.path.dirname(__file__),
        WORKFLOW_WORKSPACE_DIR.lstrip("./"),
    )
    state_saving_dir = os.path.join(
        os.path.dirname(__file__),
        WORKFLOW_STATES_DIR.lstrip("./"),
        f"run-{time_str}",
    )
    os.makedirs(agent_working_dir, exist_ok=True)
    os.makedirs(state_saving_dir, exist_ok=True)
    
    # Create planner toolkit
    planner_toolkit = Toolkit()
    
    # Create TaskPlanner with OpenRouter
    planner = TaskPlanner(
        name="Workflow-Task-Planner",
        model=OpenAIChatModel(
            model_name=args.model,
            api_key=api_key,
            stream=False,  # 禁用流式输出以避免OpenRouter API错误
            client_args={
                "base_url": OPENROUTER_BASE_URL,
                "default_headers": {
                    "HTTP-Referer": "https://github.com/agentscope-ai/agentscope",
                    "X-Title": "AgentScope Workflow Automation",
                },
                "timeout": 60.0,  # 增加超时时间
                "max_retries": 3,  # 添加重试机制
            },
        ),
        formatter=OpenAIChatFormatter(),
        memory=InMemoryMemory(),
        toolkit=planner_toolkit,
        agent_working_dir=agent_working_dir,
        state_saving_dir=state_saving_dir,
        planner_mode="enforced",
        max_iters=100,
    )
    
    # Load state if provided
    skip_user_input = False
    if args.load_state:
        logger.info(f"Loading state from {args.load_state}")
        with open(args.load_state, "r", encoding="utf-8") as f:
            state_dict = json.load(f)
        planner.load_state_dict(state_dict)
        planner.resume_planner_tools()
        skip_user_input = True
        logger.info("State loaded successfully")
    
    # Interactive conversation
    user = UserAgent("User")
    msg = None
    
    print("\n" + "="*60)
    print("🤖 Workflow Automation System")
    print("="*60)
    print("Describe your workflow needs in natural language.")
    print("Type 'exit' to quit.\n")
    
    try:
        while True:
            if skip_user_input:
                skip_user_input = False
            else:
                msg = await user(msg)
                if msg.get_text_content() == "exit":
                    print("\n👋 Goodbye!")
                    break
            
            # Process with planner
            msg = await planner(msg)
            
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        print(f"💾 State saved to: {state_saving_dir}")
    except Exception as e:
        logger.exception(e)
        print(f"\n❌ Error occurred: {e}")
        print(f"💾 State saved to: {state_saving_dir}")
    finally:
        # Save final state
        final_state_path = os.path.join(
            state_saving_dir,
            f"final_state_{datetime.now().strftime('%Y%m%d%H%M%S')}.json"
        )
        with open(final_state_path, "w", encoding="utf-8") as f:
            json.dump(planner.state_dict(), f, ensure_ascii=False, indent=4)
        logger.info(f"Final state saved to: {final_state_path}")


if __name__ == "__main__":
    asyncio.run(main())

