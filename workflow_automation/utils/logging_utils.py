# -*- coding: utf-8 -*-
"""
Enhanced logging utilities for workflow automation system.

This module provides enhanced logging capabilities including file logging,
structured logging, and progress tracking.
"""
import os
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional


def setup_workflow_logger(
    log_dir: str = "./logs",
    log_level: str = "INFO",
    log_file_prefix: str = "workflow",
) -> logging.Logger:
    """Set up enhanced logger for workflow automation system.

    Args:
        log_dir: Directory to store log files.
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        log_file_prefix: Prefix for log file names.

    Returns:
        logging.Logger: Configured logger instance.
    """
    # Create log directory
    os.makedirs(log_dir, exist_ok=True)

    # Create logger
    logger = logging.getLogger("workflow_automation")
    logger.setLevel(getattr(logging, log_level.upper()))

    # Remove existing handlers to avoid duplicates
    logger.handlers.clear()

    # Create formatters
    detailed_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    simple_formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # File handler (detailed)
    log_file = os.path.join(
        log_dir,
        f"{log_file_prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log",
    )
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(detailed_formatter)
    logger.addHandler(file_handler)

    # Console handler (simple)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, log_level.upper()))
    console_handler.setFormatter(simple_formatter)
    logger.addHandler(console_handler)

    logger.info(f"Logger initialized. Log file: {log_file}")

    return logger


def log_task_progress(
    logger: logging.Logger,
    task_id: str,
    status: str,
    details: Optional[str] = None,
):
    """Log task progress with structured format.

    Args:
        logger: Logger instance.
        task_id: Task identifier.
        status: Task status (e.g., "started", "completed", "failed").
        details: Optional details about the task.
    """
    status_icons = {
        "started": "🔄",
        "completed": "✅",
        "failed": "❌",
        "skipped": "⏭️",
        "in_progress": "🔄",
    }
    icon = status_icons.get(status.lower(), "📝")
    message = f"{icon} Task {task_id}: {status}"
    if details:
        message += f" - {details}"
    logger.info(message)


def log_workflow_summary(
    logger: logging.Logger,
    total_tasks: int,
    completed_tasks: int,
    failed_tasks: int,
    skipped_tasks: int = 0,
):
    """Log workflow execution summary.

    Args:
        logger: Logger instance.
        total_tasks: Total number of tasks.
        completed_tasks: Number of completed tasks.
        failed_tasks: Number of failed tasks.
        skipped_tasks: Number of skipped tasks.
    """
    logger.info("=" * 60)
    logger.info("Workflow Execution Summary")
    logger.info("=" * 60)
    logger.info(f"Total tasks: {total_tasks}")
    logger.info(f"✅ Completed: {completed_tasks}")
    logger.info(f"❌ Failed: {failed_tasks}")
    logger.info(f"⏭️  Skipped: {skipped_tasks}")
    logger.info("=" * 60)

