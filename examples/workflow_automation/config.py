# -*- coding: utf-8 -*-
"""
Configuration file for Workflow Automation System.
"""
import os
from typing import Optional

# OpenRouter Configuration
OPENROUTER_API_KEY = os.environ.get(
    "OPENROUTER_API_KEY",
    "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"
)

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# Default model (can be changed via command line)
DEFAULT_MODEL = "qwen/qwen3-32b"

# Other available models on OpenRouter
AVAILABLE_MODELS = [
    "openai/gpt-4o",
    "openai/gpt-4-turbo",
    "openai/gpt-3.5-turbo",
    "anthropic/claude-3.5-sonnet",
    "anthropic/claude-3-opus",
    "google/gemini-pro-1.5",
    "meta-llama/llama-3.1-70b-instruct",
    "deepseek/deepseek-chat",
    "qwen/qwen-2.5-72b-instruct",
]

# Workflow settings
WORKFLOW_WORKSPACE_DIR = "./workflow_workspace"
WORKFLOW_STATES_DIR = "./workflow_states"
MAX_RETRIES = 3  # 每次执行时的内部重试次数
MAX_FAILURES = 2  # 最大连续失败次数，达到后跳过任务
EXECUTION_TIMEOUT = 300.0  # seconds

