# -*- coding: utf-8 -*-
"""
Web Interface for Workflow Automation System using Gradio.
"""
import os
import sys
import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple, List, Dict, Any
import gradio as gr

# Add parent directory to path
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

# Import from parent directory
from agents.task_planner import TaskPlanner
from agentscope.tool import Toolkit
from planning_tools._planning_notebook import PlanningNotebook
from web_interface.workflow_manager import WorkflowManager, WorkflowInstance
from config import (
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    DEFAULT_MODEL,
    WORKFLOW_WORKSPACE_DIR,
    WORKFLOW_STATES_DIR,
)
from agentscope import init, logger
from agentscope.model import OpenAIChatModel
from agentscope.formatter import OpenAIChatFormatter
from agentscope.memory import InMemoryMemory
from agentscope.message import Msg
from utils.logging_utils import setup_workflow_logger
from utils.tool_postprocessing import add_tool_postprocessing


class WorkflowWebApp:
    """Web application for workflow automation."""
    
    def __init__(self):
        self.workflow_manager = WorkflowManager()
        self.task_planner: Optional[TaskPlanner] = None
        self.current_workflow_id: Optional[str] = None
        self.generation_history: List[Dict[str, str]] = []
        
    def _init_task_planner(self):
        """Initialize the task planner agent."""
        if self.task_planner is not None:
            return
        
        # Set up logging
        log_dir = os.path.join(Path(__file__).parent.parent, "logs")
        workflow_logger = setup_workflow_logger(
            log_dir=log_dir,
            log_level="INFO",
            log_file_prefix="web_workflow",
        )
        
        # Initialize AgentScope
        init(
            project="workflow_automation_web",
            name="web_interface",
            logging_level="INFO",
        )
        
        # Create model
        model = OpenAIChatModel(
            model_name=DEFAULT_MODEL,
            api_key=OPENROUTER_API_KEY,
            stream=False,  # 禁用streaming以避免API兼容性问题
            client_args={
                "base_url": OPENROUTER_BASE_URL,
                "default_headers": {
                    "HTTP-Referer": "https://github.com/agentscope-ai/agentscope",
                    "X-Title": "AgentScope Workflow Automation",
                },
                "timeout": 300.0,  # 增加到300秒（5分钟）以应对慢速响应
                "max_retries": 3,
            }
        )
        
        formatter = OpenAIChatFormatter()
        memory = InMemoryMemory()
        
        # Create planner toolkit
        planner_toolkit = Toolkit()
        
        # Add tool postprocessing
        add_tool_postprocessing(planner_toolkit)
        
        # Create working directories
        agent_working_dir = os.path.join(
            Path(__file__).parent.parent,
            WORKFLOW_WORKSPACE_DIR.lstrip("./"),
        )
        state_saving_dir = os.path.join(
            Path(__file__).parent.parent,
            WORKFLOW_STATES_DIR.lstrip("./"),
            f"web_run_{datetime.now().strftime('%Y%m%d%H%M%S')}",
        )
        os.makedirs(agent_working_dir, exist_ok=True)
        os.makedirs(state_saving_dir, exist_ok=True)
        
        # Create task planner
        self.task_planner = TaskPlanner(
            name="Web-Workflow-Planner",
            model=model,
            formatter=formatter,
            memory=memory,
            toolkit=planner_toolkit,
            agent_working_dir=agent_working_dir,
            state_saving_dir=state_saving_dir,
            planner_mode="enforced",
            max_iters=100,
        )
        
        logger.info("Task planner initialized")
    
    def _validate_workflow_generation(self, planning_notebook) -> Dict[str, Any]:
        """验证工作流生成是否成功
        
        Args:
            planning_notebook: PlanningNotebook 对象
            
        Returns:
            dict: 验证结果，包含 success, files, total_lines, error 等字段
        """
        result = {
            "success": False,
            "files": [],
            "total_lines": 0,
            "error": None
        }
        
        try:
            # 1. 检查 planning_notebook 是否存在
            if not planning_notebook:
                result["error"] = "PlanningNotebook 不存在"
                return result
            
            # 2. 检查 workflow_plan 是否存在
            if not planning_notebook.workflow_plan:
                result["error"] = "工作流规划不存在"
                return result
            
            # 3. 检查 workflow_output_dir 是否存在
            if not planning_notebook.workflow_output_dir:
                result["error"] = "工作流输出目录未设置"
                return result
            
            workflow_dir = Path(planning_notebook.workflow_output_dir)
            if not workflow_dir.exists():
                result["error"] = f"工作流目录不存在: {workflow_dir}"
                return result
            
            # 4. 检查是否有任务
            if not planning_notebook.workflow_plan.tasks:
                result["error"] = "没有任务需要生成"
                return result
            
            # 5. 验证每个任务的文件
            valid_files = []
            total_lines = 0
            missing_files = []
            
            # 获取工作流目录中的所有Python文件
            workflow_dir_path = Path(workflow_dir)
            all_py_files = list(workflow_dir_path.glob("*.py"))
            found_files = {f.name: f for f in all_py_files}
            
            for task in planning_notebook.workflow_plan.tasks:
                task_id = task.task_spec.task_id if hasattr(task.task_spec, 'task_id') else 'unknown'
                file_found = False
                
                # 首先检查 task.workflow_file_path
                if task.workflow_file_path:
                    file_path = Path(task.workflow_file_path)
                    if file_path.exists() and file_path.is_file():
                        file_found = True
                        validated_path = file_path
                    else:
                        # 如果路径不存在，尝试在工作流目录中查找
                        file_name = file_path.name
                        if file_name in found_files:
                            file_found = True
                            validated_path = found_files[file_name]
                            # 更新 task.workflow_file_path 为实际路径
                            task.workflow_file_path = str(validated_path)
                else:
                    # 如果没有 workflow_file_path，尝试根据 task_id 查找文件
                    # 可能的文件名格式：workflow_{task_id}.py, {task_id}.py, workflow_task{id}.py
                    possible_names = [
                        f"workflow_{task_id}.py",
                        f"{task_id}.py",
                        f"workflow_task{task_id.replace('task', '')}.py",
                    ]
                    
                    for name in possible_names:
                        if name in found_files:
                            file_found = True
                            validated_path = found_files[name]
                            # 设置 task.workflow_file_path
                            task.workflow_file_path = str(validated_path)
                            break
                
                if file_found:
                    # 验证文件不为空
                    try:
                        file_size = validated_path.stat().st_size
                        if file_size < 50:  # 至少50字节
                            missing_files.append(f"{validated_path.name} (文件过小: {file_size} 字节)")
                            continue
                        
                        # 验证文件格式（检查是否有实际换行符）
                        with open(validated_path, "r", encoding="utf-8") as f:
                            content = f.read()
                            lines = content.splitlines()
                            
                            if len(lines) < 3:  # 至少3行代码
                                missing_files.append(f"{validated_path.name} (代码行数过少: {len(lines)} 行)")
                                continue
                            
                            # 检查是否包含基本的Python语法元素
                            if "import" not in content and "from" not in content:
                                missing_files.append(f"{validated_path.name} (缺少必要的导入语句)")
                                continue
                            
                            valid_files.append(str(validated_path))
                            total_lines += len(lines)
                    except Exception as e:
                        missing_files.append(f"{validated_path.name} (读取失败: {str(e)})")
                else:
                    # 列出工作流目录中实际存在的文件，帮助调试
                    available_files = ", ".join([f.name for f in all_py_files[:5]])
                    missing_files.append(
                        f"任务 {task_id} (未生成文件或路径不匹配)"
                        + (f"。目录中的文件: {available_files}" if available_files else "")
                    )
            
            # 6. 判断验证结果
            if valid_files:
                result["success"] = True
                result["files"] = valid_files
                result["total_lines"] = total_lines
                
                if missing_files:
                    result["warning"] = f"部分文件验证失败: {', '.join(missing_files[:3])}"
            else:
                result["error"] = f"没有有效的文件生成。失败的文件: {', '.join(missing_files[:5])}"
            
            return result
            
        except Exception as e:
            result["error"] = f"验证过程出错: {str(e)}"
            logger.error(f"Workflow validation error: {e}", exc_info=True)
            return result
    
    def generate_workflow(
        self,
        user_requirement: str,
        history: List[Tuple[str, str]]
    ) -> Tuple[str, List[Tuple[str, str]]]:
        """Generate a workflow from user requirement."""
        if not user_requirement.strip():
            return "请输入您的工作流需求。", history
        
        try:
            # Initialize task planner if needed
            self._init_task_planner()
            
            # Create a new workflow instance
            workflow = self.workflow_manager.create_workflow(
                name=f"Workflow_{len(self.workflow_manager.workflows) + 1}",
                description=user_requirement
            )
            self.current_workflow_id = workflow.workflow_id
            
            # Add user message to history
            history.append((user_requirement, ""))
            
            # Update status
            self.workflow_manager.update_workflow_status(
                workflow.workflow_id,
                "generating"
            )
            
            # Generate workflow using task planner (run async in sync context)
            # Create a Msg object for the agent with explicit instructions
            user_msg = Msg(
                name="user",
                content=(
                    f"用户需求：{user_requirement}\n\n"
                    "请按照以下步骤完成工作流生成：\n"
                    "1. 分析需求并分解任务\n"
                    "2. 为每个任务生成完整的工作流代码文件\n"
                    "3. 确保生成的代码格式正确（使用实际换行符，不是转义的\\n）\n"
                    "4. 验证所有文件都已成功生成\n"
                    "5. 确保代码可以直接执行（包含必要的导入和main函数）\n\n"
                    "请生成完整的工作流，确保所有任务都完成。"
                ),
                role="user"
            )
            response = asyncio.run(
                self.task_planner(user_msg)
            )
            
            # Get response text
            response_text = ""
            # Handle Msg object (from agent reply)
            if hasattr(response, 'get_text_content'):
                response_text = response.get_text_content()
            elif hasattr(response, 'content'):
                if isinstance(response.content, str):
                    response_text = response.content
                elif isinstance(response.content, list):
                    # Handle list of content blocks
                    text_parts = []
                    for item in response.content:
                        if isinstance(item, dict):
                            # Handle dict blocks (TextBlock, etc.)
                            if item.get("type") == "text":
                                text_parts.append(item.get("text", ""))
                            else:
                                text_parts.append(str(item))
                        elif hasattr(item, 'text'):
                            # Handle TextBlock objects
                            text_parts.append(item.text)
                        else:
                            text_parts.append(str(item))
                    response_text = "\n".join(text_parts)
            else:
                response_text = str(response)
            
            # Check if workflow was generated successfully and validate
            planning_notebook = self.task_planner.planning_notebook
            validation_result = self._validate_workflow_generation(planning_notebook)
            
            if validation_result["success"]:
                workflow_dir = planning_notebook.workflow_output_dir
                if workflow_dir:
                    workflow.workflow_dir = workflow_dir
                    self.workflow_manager.update_workflow_status(
                        workflow.workflow_id,
                        "ready"
                    )
                    
                    # 构建详细的成功信息
                    success_info = f"\n\n✅ 工作流已成功生成！\n"
                    success_info += f"工作流ID: {workflow.workflow_id}\n"
                    success_info += f"工作流目录: {workflow_dir}\n"
                    
                    if validation_result.get("files"):
                        success_info += f"\n生成的文件 ({len(validation_result['files'])} 个):\n"
                        for file_path in validation_result["files"]:
                            file_name = os.path.basename(file_path)
                            file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
                            success_info += f"  - {file_name} ({file_size} 字节)\n"
                    
                    if validation_result.get("total_lines"):
                        success_info += f"\n总代码行数: {validation_result['total_lines']} 行\n"
                    
                    response_text += success_info
                else:
                    response_text += "\n\n⚠️ 工作流生成中，但输出目录未设置，请稍候..."
            else:
                # 生成失败或验证失败
                error_details = validation_result.get("error", "未知错误")
                response_text += f"\n\n❌ 工作流生成验证失败: {error_details}"
                response_text += "\n\n请检查日志或重新尝试生成。"
                self.workflow_manager.update_workflow_status(
                    workflow.workflow_id,
                    "error"
                )
            
            # Update history
            history[-1] = (history[-1][0], response_text)
            
            # Save to generation history
            self.generation_history.append({
                "workflow_id": workflow.workflow_id,
                "requirement": user_requirement,
                "response": response_text
            })
            
            return "", history
            
        except Exception as e:
            error_msg = f"生成工作流时出错: {str(e)}"
            logger.error(error_msg, exc_info=True)
            history.append((user_requirement, error_msg))
            return "", history
    
    def list_workflows(self) -> str:
        """List all workflows."""
        workflows = self.workflow_manager.list_workflows()
        
        if not workflows:
            return "暂无工作流。"
        
        result = "## 工作流列表\n\n"
        for wf in workflows:
            status_emoji = {
                "generating": "⏳",
                "ready": "✅",
                "running": "🟢",
                "stopped": "⏹️",
                "error": "❌"
            }.get(wf["status"], "❓")
            
            result += f"{status_emoji} **{wf['name']}** (ID: {wf['workflow_id']})\n"
            result += f"   - 状态: {wf['status']}\n"
            result += f"   - 描述: {wf['description'][:50]}...\n"
            result += f"   - 创建时间: {wf['created_at']}\n"
            if wf.get('studio_url'):
                result += f"   - Studio: {wf['studio_url']}\n"
            result += "\n"
        
        return result
    
    def start_workflow(self, workflow_id: str) -> str:
        """Start a workflow."""
        if not workflow_id.strip():
            return "请输入工作流ID。"
        
        success = self.workflow_manager.start_workflow(workflow_id)
        
        if success:
            workflow = self.workflow_manager.get_workflow(workflow_id)
            studio_url = workflow.studio_url if workflow else "http://localhost:3000"
            return f"✅ 工作流 {workflow_id} 已启动！\n\n请在 AgentScope Studio 中查看: {studio_url}"
        else:
            return f"❌ 启动工作流 {workflow_id} 失败。请检查工作流状态。"
    
    def stop_workflow(self, workflow_id: str) -> str:
        """Stop a workflow."""
        if not workflow_id.strip():
            return "请输入工作流ID。"
        
        success = self.workflow_manager.stop_workflow(workflow_id)
        
        if success:
            return f"✅ 工作流 {workflow_id} 已停止。"
        else:
            return f"❌ 停止工作流 {workflow_id} 失败。"
    
    def delete_workflow(self, workflow_id: str) -> str:
        """Delete a workflow."""
        if not workflow_id.strip():
            return "请输入工作流ID。"
        
        success = self.workflow_manager.delete_workflow(workflow_id)
        
        if success:
            return f"✅ 工作流 {workflow_id} 已删除。"
        else:
            return f"❌ 删除工作流 {workflow_id} 失败。"
    
    def create_interface(self):
        """Create the Gradio interface."""
        with gr.Blocks(title="Workflow Automation System", theme=gr.themes.Soft()) as app:
            gr.Markdown("# 🤖 Workflow Automation System")
            gr.Markdown("描述您的需求，系统将自动生成并启动工作流到 AgentScope Studio。")
            
            with gr.Tabs():
                # Tab 1: Generate Workflow
                with gr.Tab("生成工作流"):
                    gr.Markdown("### 💬 对话式工作流生成")
                    gr.Markdown("描述您的工作流需求，系统将自动生成代码。如果不满意，可以继续对话进行修改。")
                    
                    chatbot = gr.Chatbot(
                        label="对话",
                        height=400,
                        show_label=True
                    )
                    
                    with gr.Row():
                        msg_input = gr.Textbox(
                            label="输入需求",
                            placeholder="例如：创建一个多Agent对话系统，包含一个老师和两个学生讨论学习计划",
                            lines=3,
                            scale=4
                        )
                        submit_btn = gr.Button("生成", variant="primary", scale=1)
                    
                    msg_input.submit(
                        self.generate_workflow,
                        inputs=[msg_input, chatbot],
                        outputs=[msg_input, chatbot]
                    )
                    submit_btn.click(
                        self.generate_workflow,
                        inputs=[msg_input, chatbot],
                        outputs=[msg_input, chatbot]
                    )
                
                # Tab 2: Manage Workflows
                with gr.Tab("管理工作流"):
                    gr.Markdown("### 📋 工作流管理")
                    
                    with gr.Row():
                        refresh_btn = gr.Button("刷新列表", variant="secondary")
                        workflow_list = gr.Markdown("点击刷新按钮查看工作流列表")
                    
                    refresh_btn.click(
                        self.list_workflows,
                        outputs=workflow_list
                    )
                    
                    gr.Markdown("### 🚀 启动/停止工作流")
                    
                    with gr.Row():
                        workflow_id_input = gr.Textbox(
                            label="工作流ID",
                            placeholder="输入要操作的工作流ID",
                            scale=2
                        )
                        start_btn = gr.Button("启动", variant="primary", scale=1)
                        stop_btn = gr.Button("停止", variant="stop", scale=1)
                        delete_btn = gr.Button("删除", variant="stop", scale=1)
                    
                    workflow_status = gr.Textbox(
                        label="操作结果",
                        lines=3,
                        interactive=False
                    )
                    
                    start_btn.click(
                        self.start_workflow,
                        inputs=workflow_id_input,
                        outputs=workflow_status
                    )
                    stop_btn.click(
                        self.stop_workflow,
                        inputs=workflow_id_input,
                        outputs=workflow_status
                    )
                    delete_btn.click(
                        self.delete_workflow,
                        inputs=workflow_id_input,
                        outputs=workflow_status
                    )
                    
                    gr.Markdown("""
                    ### 📝 使用说明
                    1. **生成工作流**：在"生成工作流"标签页中输入需求，系统会自动生成工作流代码
                    2. **启动工作流**：在"管理工作流"标签页中，输入工作流ID并点击"启动"
                    3. **查看工作流**：启动后，在 AgentScope Studio (http://localhost:3000) 中查看和交互
                    4. **修改工作流**：如果生成的工作流不符合需求，可以在"生成工作流"标签页中继续对话进行修改
                    """)
            
            # Auto-refresh workflow list on load
            app.load(
                self.list_workflows,
                outputs=workflow_list
            )
        
        return app


def main():
    """Main entry point."""
    app_instance = WorkflowWebApp()
    app = app_instance.create_interface()
    
    print("=" * 60)
    print("🌐 Workflow Automation Web Interface")
    print("=" * 60)
    print("📝 访问地址: http://localhost:7860")
    print("💡 确保 AgentScope Studio 正在运行: as_studio")
    print("=" * 60)
    
    app.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False
    )


if __name__ == "__main__":
    main()

