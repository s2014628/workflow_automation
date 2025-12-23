# -*- coding: utf-8 -*-
"""
Workflow Manager for managing multiple workflow instances.
"""
import os
import json
import subprocess
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
import threading
import time

from agentscope import logger


@dataclass
class WorkflowInstance:
    """Represents a workflow instance."""
    workflow_id: str
    name: str
    description: str
    status: str  # "generating", "ready", "running", "stopped", "error"
    workflow_dir: str
    created_at: str
    started_at: Optional[str] = None
    stopped_at: Optional[str] = None
    process: Optional[subprocess.Popen] = None
    error_message: Optional[str] = None
    studio_url: Optional[str] = None


class WorkflowManager:
    """Manages workflow instances and their lifecycle."""
    
    def __init__(self, workspace_dir: str = "./workflow_workspace/generated_workflows"):
        self.workspace_dir = Path(workspace_dir)
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        self.workflows: Dict[str, WorkflowInstance] = {}
        self.studio_url = "http://localhost:3000"
        
    def create_workflow(
        self,
        name: str,
        description: str,
        workflow_dir: Optional[str] = None
    ) -> WorkflowInstance:
        """Create a new workflow instance."""
        workflow_id = f"workflow_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        if workflow_dir is None:
            workflow_dir = str(self.workspace_dir / workflow_id)
        else:
            workflow_dir = str(Path(workflow_dir).absolute())
        
        workflow = WorkflowInstance(
            workflow_id=workflow_id,
            name=name,
            description=description,
            status="generating",
            workflow_dir=workflow_dir,
            created_at=datetime.now().isoformat(),
        )
        
        self.workflows[workflow_id] = workflow
        return workflow
    
    def update_workflow_status(
        self,
        workflow_id: str,
        status: str,
        error_message: Optional[str] = None
    ) -> bool:
        """Update workflow status."""
        if workflow_id not in self.workflows:
            return False
        
        workflow = self.workflows[workflow_id]
        workflow.status = status
        
        if status == "running":
            workflow.started_at = datetime.now().isoformat()
        elif status == "stopped":
            workflow.stopped_at = datetime.now().isoformat()
        
        if error_message:
            workflow.error_message = error_message
        
        return True
    
    def start_workflow(
        self,
        workflow_id: str,
        studio_url: Optional[str] = None
    ) -> bool:
        """Start a workflow in AgentScope Studio."""
        if workflow_id not in self.workflows:
            return False
        
        workflow = self.workflows[workflow_id]
        
        if workflow.status == "running":
            logger.warning(f"Workflow {workflow_id} is already running")
            return False
        
        # Find the main workflow file
        workflow_path = Path(workflow.workflow_dir)
        main_file = None
        
        # Priority order:
        # 1. run_workflow.py (unified execution script)
        # 2. workflow_task*.py files (task-specific files)
        # 3. workflow_*.py files (other workflow files)
        # 4. Any .py file that looks like a main entry point
        
        if (workflow_path / "run_workflow.py").exists():
            main_file = workflow_path / "run_workflow.py"
        else:
            # Try workflow_task*.py files
            task_files = sorted(workflow_path.glob("workflow_task*.py"))
            if task_files:
                main_file = task_files[-1]  # Use the last task file
            else:
                # Try workflow_*.py files (newer format)
                workflow_files = sorted(workflow_path.glob("workflow_*.py"))
                if workflow_files:
                    # Prefer files with "main", "run", "discussion", "interaction" in name
                    preferred_files = [f for f in workflow_files if any(
                        keyword in f.stem.lower() 
                        for keyword in ["main", "run", "discussion", "interaction", "collaborative"]
                    )]
                    if preferred_files:
                        main_file = preferred_files[0]
                    else:
                        main_file = workflow_files[0]  # Use the first one
                else:
                    # Last resort: any .py file that's not __init__.py
                    all_py_files = [f for f in workflow_path.glob("*.py") 
                                   if f.name != "__init__.py"]
                    if all_py_files:
                        main_file = all_py_files[0]
        
        if not main_file or not main_file.exists():
            error_msg = (
                f"Workflow file not found in {workflow.workflow_dir}. "
                f"Expected: run_workflow.py, workflow_task*.py, or workflow_*.py"
            )
            logger.error(error_msg)
            self.update_workflow_status(
                workflow_id,
                "error",
                error_msg
            )
            return False
        
        # Use studio_url from parameter or instance
        studio_url = studio_url or workflow.studio_url or self.studio_url
        
        try:
            # Start the workflow process
            env = os.environ.copy()
            env["PYTHONPATH"] = str(Path(__file__).parent.parent.parent) + ":" + env.get("PYTHONPATH", "")
            
            # Run the workflow with Studio connection
            # Check if the file supports --web argument by checking for argparse
            cmd = ["python", str(main_file)]
            
            # Only add --web studio if the file likely supports it
            # (has argparse or similar argument parsing)
            try:
                with open(main_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    if 'argparse' in content or '--web' in content:
                        cmd.extend(["--web", "studio"])
            except Exception:
                # If we can't read the file, try with --web anyway
                cmd.extend(["--web", "studio"])
            
            # Use unbuffered output to see errors immediately
            process = subprocess.Popen(
                cmd,
                cwd=str(workflow_path),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,  # Merge stderr into stdout
                text=True,
                bufsize=1,  # Line buffered
                universal_newlines=True
            )
            
            workflow.process = process
            workflow.studio_url = studio_url
            
            logger.info(f"Started workflow {workflow_id} with PID {process.pid}")
            logger.info(f"Command: {' '.join(cmd)}")
            logger.info(f"Working directory: {workflow_path}")
            
            # Start a background thread to monitor the process and log output in real-time
            def monitor_process():
                """Monitor process output and log errors in real-time"""
                try:
                    # Read output line by line
                    output_lines = []
                    error_lines = []
                    
                    # Wait a short time to see initial output
                    time.sleep(1)
                    
                    # Check if process is still running
                    if process.poll() is not None:
                        # Process has already terminated - read all output
                        stdout, _ = process.communicate(timeout=5)
                        if stdout:
                            output_lines = stdout.split('\n')
                            for line in output_lines[:50]:  # First 50 lines
                                if line.strip():
                                    logger.info(f"Workflow {workflow_id} output: {line}")
                        
                        # Check return code
                        if process.returncode != 0:
                            error_msg = f"工作流进程退出，返回码: {process.returncode}"
                            if output_lines:
                                # Get last few error lines
                                error_snippet = '\n'.join(output_lines[-10:])
                                error_msg += f"\n最后输出:\n{error_snippet}"
                            else:
                                error_msg += "\n(无输出信息)"
                            
                            logger.error(f"Workflow {workflow_id} failed: {error_msg}")
                            self.update_workflow_status(workflow_id, "error", error_msg)
                            return
                    else:
                        # Process is still running - mark as running
                        logger.info(f"Workflow {workflow_id} is running (PID: {process.pid})")
                        self.update_workflow_status(workflow_id, "running")
                        
                        # Continue monitoring in background
                        def read_output():
                            """Read output lines as they come"""
                            try:
                                for line in iter(process.stdout.readline, ''):
                                    if line:
                                        line = line.rstrip()
                                        logger.info(f"Workflow {workflow_id}: {line}")
                                        # Check for common error patterns
                                        if any(keyword in line.lower() for keyword in 
                                               ['error', 'exception', 'traceback', 'failed', '无法连接']):
                                            logger.warning(f"Workflow {workflow_id} potential error: {line}")
                            except Exception as e:
                                logger.error(f"Error reading workflow output: {e}")
                        
                        output_thread = threading.Thread(target=read_output, daemon=True)
                        output_thread.start()
                        
                        # Check process status periodically
                        def periodic_check():
                            """Periodically check if process is still running"""
                            while True:
                                time.sleep(5)
                                if process.poll() is not None:
                                    # Process terminated
                                    logger.warning(f"Workflow {workflow_id} process terminated (PID: {process.pid})")
                                    if process.returncode != 0:
                                        self.update_workflow_status(
                                            workflow_id, 
                                            "error", 
                                            f"进程意外退出，返回码: {process.returncode}"
                                        )
                                    else:
                                        self.update_workflow_status(workflow_id, "stopped")
                                    break
                        
                        check_thread = threading.Thread(target=periodic_check, daemon=True)
                        check_thread.start()
                        
                except Exception as e:
                    logger.error(f"Error monitoring workflow {workflow_id}: {e}")
                    import traceback
                    logger.error(traceback.format_exc())
            
            monitor_thread = threading.Thread(target=monitor_process, daemon=True)
            monitor_thread.start()
            
            # Give it a moment to start, then verify it's actually running
            time.sleep(0.5)
            if process.poll() is not None:
                # Process already died
                stdout, _ = process.communicate()
                error_msg = f"工作流进程立即退出，返回码: {process.returncode}"
                if stdout:
                    error_msg += f"\n输出:\n{stdout[:500]}"
                logger.error(error_msg)
                self.update_workflow_status(workflow_id, "error", error_msg)
                return False
            
            # Process is running
            self.update_workflow_status(workflow_id, "running")
            return True
            
        except Exception as e:
            error_msg = f"Failed to start workflow: {str(e)}"
            logger.error(error_msg)
            self.update_workflow_status(workflow_id, "error", error_msg)
            return False
    
    def stop_workflow(self, workflow_id: str) -> bool:
        """Stop a running workflow."""
        if workflow_id not in self.workflows:
            return False
        
        workflow = self.workflows[workflow_id]
        
        if workflow.status != "running":
            logger.warning(f"Workflow {workflow_id} is not running")
            return False
        
        if workflow.process:
            try:
                workflow.process.terminate()
                # Wait a bit for graceful shutdown
                try:
                    workflow.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    workflow.process.kill()
                
                logger.info(f"Stopped workflow {workflow_id}")
                self.update_workflow_status(workflow_id, "stopped")
                return True
            except Exception as e:
                error_msg = f"Failed to stop workflow: {str(e)}"
                logger.error(error_msg)
                self.update_workflow_status(workflow_id, "error", error_msg)
                return False
        
        return False
    
    def get_workflow(self, workflow_id: str) -> Optional[WorkflowInstance]:
        """Get workflow instance by ID."""
        return self.workflows.get(workflow_id)
    
    def list_workflows(self) -> List[Dict[str, Any]]:
        """List all workflows."""
        result = []
        for workflow in self.workflows.values():
            # Create a dictionary manually, excluding non-serializable fields
            workflow_dict = {
                "workflow_id": workflow.workflow_id,
                "name": workflow.name,
                "description": workflow.description,
                "status": workflow.status,
                "workflow_dir": workflow.workflow_dir,
                "created_at": workflow.created_at,
                "started_at": workflow.started_at,
                "stopped_at": workflow.stopped_at,
                "error_message": workflow.error_message,
                "studio_url": workflow.studio_url,
                # Exclude 'process' field as it contains non-serializable objects
                "process_pid": workflow.process.pid if workflow.process else None,
            }
            result.append(workflow_dict)
        return result
    
    def delete_workflow(self, workflow_id: str) -> bool:
        """Delete a workflow (stop it first if running)."""
        if workflow_id not in self.workflows:
            return False
        
        workflow = self.workflows[workflow_id]
        
        # Stop if running
        if workflow.status == "running":
            self.stop_workflow(workflow_id)
        
        # Remove from dictionary
        del self.workflows[workflow_id]
        
        logger.info(f"Deleted workflow {workflow_id}")
        return True
    
    def check_workflow_status(self, workflow_id: str) -> Optional[str]:
        """Check if workflow process is still running."""
        if workflow_id not in self.workflows:
            return None
        
        workflow = self.workflows[workflow_id]
        
        if workflow.process:
            # Check if process is still alive
            if workflow.process.poll() is not None:
                # Process has terminated
                if workflow.status == "running":
                    self.update_workflow_status(workflow_id, "stopped")
                return "stopped"
            return "running"
        
        return workflow.status

