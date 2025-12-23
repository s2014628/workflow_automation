# -*- coding: utf-8 -*-
"""
Tool response postprocessing utilities.

This module provides functions to post-process tool responses to prevent
content overflow and improve system stability.
"""
from agentscope.tool import ToolResponse
from agentscope.message import ToolUseBlock, TextBlock


def chunking_too_long_tool_response(
    tool_use: ToolUseBlock,
    tool_response: ToolResponse,
) -> ToolResponse:
    """Post-process tool responses to prevent content overflow.

    This function ensures that tool responses don't exceed a predefined budget
    to prevent overwhelming the model with too much information. It truncates
    text content while preserving the structure of the response.

    Args:
        tool_use: The tool use block that triggered the response.
        tool_response: The tool response to potentially truncate.

    Returns:
        ToolResponse: The processed tool response with truncated content if needed.

    Note:
        The budget is set to approximately 40K tokens (8194 * 5 characters)
        to ensure responses remain manageable for the language model.
    """
    # Set budget to prevent overwhelming the model with too much content
    budget = 8194 * 5  # Approximately 40KB of content

    for i, block in enumerate(tool_response.content):
        if isinstance(block, dict) and block.get("type") == "text":
            text = block.get("text", "")
            text_len = len(text)

            # If budget is exhausted, truncate remaining blocks
            if budget <= 0:
                tool_response.content = tool_response.content[:i]
                break

            # If this block exceeds remaining budget, truncate it
            if text_len > budget:
                # Calculate truncation threshold (80% of proportional budget)
                threshold = int(budget / text_len * len(text) * 0.8)
                tool_response.content[i]["text"] = text[:threshold]
                # Add truncation notice
                tool_response.content[i]["text"] += (
                    f"\n\n[内容已截断，原始长度: {text_len} 字符，"
                    f"已显示: {threshold} 字符]"
                )

            budget -= text_len

    return tool_response


def add_tool_postprocessing(toolkit, tool_names: list[str] | None = None):
    """Add postprocessing functions to specific tools in a toolkit.

    Args:
        toolkit: The toolkit containing tools to modify.
        tool_names: List of tool names to apply postprocessing to.
                   If None, applies to all tools that might return large content.
    """
    if tool_names is None:
        # Default tools that might return large content
        tool_names = [
            "execute_python_code",
            "review_code",
            "review_and_execute_workflow",
            "execute_complete_workflow",
        ]

    for tool_name in tool_names:
        if tool_name in toolkit.tools:
            toolkit.tools[tool_name].postprocess_func = chunking_too_long_tool_response

