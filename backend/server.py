# --- Unified Step-by-Step Plan Execution Utility ---
def execute_plan_sequentially(tasks):
    context = ""
    results = []
    for idx, task in enumerate(tasks):
        command = task.get("command")
        # Pass previous output as context to the next step
        prompt = command
        if context:
            prompt = f"# Previous output (for context):\n{context}\n\nNow run:\n{command}"

        # Check for dangerous command
        is_dangerous, explanation = False, ''
        try:
            from config import is_dangerous_command
            is_dangerous, explanation = is_dangerous_command(command)
        except Exception:
            pass
        if is_dangerous:
            # Stop and ask for user confirmation
            results.append({
                "step": idx + 1,
                "command": command,
                "output": "",
                "error": "User confirmation required: " + explanation,
                "success": False,
                "explanation": f"This command is considered unsafe: {explanation}. Please confirm to proceed."
            })
            break

        result = execute_command(command)
        # AI explanation for this step
        explanation_text = generate_response(
            f"Command: {command}\nOutput:\n{result['output']}\nError:\n{result['error']}\nSummarize and explain this step."
        )
        results.append({
            "step": idx + 1,
            "command": command,
            "output": result["output"],
            "error": result["error"],
            "success": result.get("success", False),
            "explanation": explanation_text
        })
        context = result["output"]
    return results

# ...existing code...

#!/usr/bin/env python3
#!/usr/bin/env python3
"""
CYART Backend Server - Enhanced with All Core Functionalities
Handles Todo Management, Security Analysis, RAG system and API endpoints
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import sys
import os
from typing import Optional, List, Dict
import json
from datetime import datetime
from contextlib import asynccontextmanager

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from config import (
        generate_response, test_api_connection, execute_command, create_todo_list,
        get_todo_status, execute_todo_tasks, get_rag_stats, search_chat_history,
        add_chat_message, analyze_command_security, get_timeout_for_command, daily_routine_tasks
    )
    from job_manager import job_manager
    from rag_system import RAGChatHistory
    from todo_manager import TodoManager, TaskPriority, TaskStatus
    from security_manager import SecurityManager, RiskLevel
except ImportError as e:
    print(f"Error importing modules: {e}")
    sys.exit(1)


def is_long_running_command(cmd: str) -> bool:
    """Return True if the command is expected to be long-running based on configured timeouts."""
    try:
        timeout = get_timeout_for_command(cmd)
        return timeout >= 300
    except Exception:
        return False

# Global instances
rag_system = None
todo_manager = None
security_manager = None
chat_history = []
session_id = "default"

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize all systems on startup"""
    global rag_system, todo_manager, security_manager
    try:
        rag_system = RAGChatHistory()
        todo_manager = TodoManager()
        security_manager = SecurityManager()
        print(" All core systems initialized successfully")
    except Exception as e:
        print(f" System initialization failed: {e}")
    yield

app = FastAPI(title="CYART Backend - Enhanced", version="2.0.0", lifespan=lifespan)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request Models
class ChatRequest(BaseModel):
    message: str
    mode: str = "ask"  # "ask" or "agent"
    use_rag: bool = True

class CommandRequest(BaseModel):
    command: str
    force_execute: bool = False

class TodoRequest(BaseModel):
    user_request: str
    mode: str = "agent"

class TaskUpdateRequest(BaseModel):
    task_id: str
    status: str  # pending, in_progress, completed, failed

class SearchRequest(BaseModel):
    query: str
    limit: int = 10

class SecurityAnalysisRequest(BaseModel):
    command: str

class ConfirmationRequest(BaseModel):
    command: str
    confirmed: bool


class DailyRoutineRequest(BaseModel):
    action: str = "preview"  # 'preview' or 'start'
    extra: Optional[str] = None  # natural language additional instructions
    auto_confirm: bool = False  # if true, bypass confirmation checks (use with care)

# Response Models
class ChatResponse(BaseModel):
    response: str
    timestamp: str
    mode: str
    rag_context: bool = False

class CommandResponse(BaseModel):
    success: bool
    output: str = ""
    error: str = ""
    needs_approval: bool = False
    security_info: Dict = {}
    analysis: str = ""

class TodoResponse(BaseModel):
    success: bool
    tasks: List[str] = []
    count: int = 0
    message: str = ""
    error: str = ""

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "CYART Backend Server - Enhanced Version",
        "rag_available": rag_system is not None,
        "todo_available": todo_manager is not None,
        "security_available": security_manager is not None,
        "timestamp": datetime.now().isoformat(),
        "version": "2.0.0"
    }

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Enhanced chat with RAG context and mode awareness"""
    global chat_history, session_id
    
    try:
        # Add user message to RAG system if available
        if rag_system:
            add_chat_message("user", request.message, "text", request.mode, session_id)
        
        # Add user message to local history
        chat_history.append({
            "role": "user",
            "content": request.message,
            "timestamp": datetime.now().isoformat(),
            "mode": request.mode
        })
        
        # Generate response with enhanced context
        response_text = generate_response(request.message, request.mode)
        
        # Add assistant response to RAG system
        if rag_system:
            add_chat_message("assistant", response_text, "text", request.mode, session_id)
        
        # Add assistant response to local history
        chat_history.append({
            "role": "assistant", 
            "content": response_text,
            "timestamp": datetime.now().isoformat(),
            "mode": request.mode
        })
        
        return ChatResponse(
            response=response_text,
            timestamp=datetime.now().isoformat(),
            mode=request.mode,
            rag_context=request.use_rag and rag_system is not None
        )
        
    except Exception as e:
        print(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/command/execute", response_model=CommandResponse)
async def execute_command_endpoint(request: CommandRequest):
    """Execute command with security analysis"""
    try:
        # Force execute if requested, otherwise use normal flow
        if request.force_execute:
            result = execute_command(request.command)
        else:
            result = execute_command(request.command)
        
        return CommandResponse(
            success=result.get('success', False),
            output=result.get('output', ''),
            error=result.get('error', ''),
            needs_approval=result.get('needs_approval', False),
            security_info=result.get('security_info', {}),
            analysis=result.get('analysis', '')
        )
        
    except Exception as e:
        print(f"Command execution error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/command/analyze")
async def analyze_command(request: SecurityAnalysisRequest):
    """Analyze command security without executing"""
    try:
        result = analyze_command_security(request.command)
        return result
        
    except Exception as e:
        print(f"Security analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/todo/create", response_model=TodoResponse)
async def create_todo(request: TodoRequest):
    """Create todo list from user request"""
    try:
        result = create_todo_list(request.user_request, request.mode)
        
        return TodoResponse(
            success=result.get('success', False),
            tasks=result.get('tasks', []),
            count=result.get('count', 0),
            message=result.get('message', ''),
            error=result.get('error', '')
        )
        
    except Exception as e:
        print(f"Todo creation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/todo/status")
async def get_todo_status_endpoint():
    """Get current todo status and tasks"""
    try:
        result = get_todo_status()
        return result
        
    except Exception as e:
        print(f"Todo status error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/todo/execute")
async def execute_todos():
    """Execute pending todo tasks"""
    try:
        result = execute_todo_tasks()
        return result
        
    except Exception as e:
        print(f"Todo execution error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post('/execute-agent-task')
async def execute_agent_task(payload: Dict):
    """Execute a single agent task and return a consistent result object.

    Expected payload: { task_id: <id>, todo_list: [ {id, task, command, completed} ] }
    """
    try:
        task_id = payload.get('task_id')
        todo_list = payload.get('todo_list', [])

        # Find task in provided list
        task = next((t for t in todo_list if t.get('id') == task_id), None)
        if not task:
            return { 'error': 'Task not found', 'task': None }

        # If no command, mark as completed (no-op)
        if not task.get('command'):
            # Update local todo manager if available
            if todo_manager:
                try:
                    todo_manager.update_task_status(str(task_id), TaskStatus.COMPLETED)
                except:
                    pass

            updated_task = { **task, 'completed': True }
            return { 'task': task, 'result': { 'success': True, 'output': '', 'error': '' }, 'updated_todos': [updated_task if t.get('id')==task_id else t for t in todo_list] }

        # Execute command with security checks
        sec = security_manager.analyze_command(task.get('command')) if security_manager else { 'risk_level': RiskLevel.LOW }
        if sec and hasattr(sec.get('risk_level'), 'value') and sec.get('risk_level').value == 'HIGH':
            return { 'task': task, 'result': { 'success': False, 'output': '', 'error': 'High risk command requires approval' }, 'updated_todos': todo_list }


        # If long-running, run as background job and return job_id
        if is_long_running_command(task.get('command')):
            job_id = job_manager.start_job(execute_command, task.get('command'))
            return { 'task': task, 'job_id': job_id, 'result': None, 'updated_todos': todo_list }

        result = execute_command(task.get('command'))

        # Update todo manager state if available
        if todo_manager:
            try:
                if result.get('success'):
                    todo_manager.update_task_status(str(task_id), TaskStatus.COMPLETED, output=result.get('output'), error=result.get('error'))
                else:
                    todo_manager.update_task_status(str(task_id), TaskStatus.FAILED, error=result.get('error'))
            except Exception:
                pass

        # Build updated todos list
        updated_todos = []
        for t in todo_list:
            if t.get('id') == task_id:
                updated_t = { **t, 'completed': bool(result.get('success')) }
                updated_todos.append(updated_t)
            else:
                updated_todos.append(t)

        return { 'task': task, 'result': { 'success': result.get('success', False), 'output': (result.get('output') or '').strip(), 'error': (result.get('error') or '').strip() }, 'updated_todos': updated_todos }

    except Exception as e:
        print(f"Execute agent task error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get('/job-status/{job_id}')
async def job_status(job_id: str):
    """Return job manager status for a background job."""
    job = job_manager.get_status(job_id)
    if not job:
        raise HTTPException(status_code=404, detail='Job not found')
    return job

@app.put("/todo/task/{task_id}")
async def update_task_status(task_id: str, request: TaskUpdateRequest):
    """Update task status"""
    try:
        if todo_manager:
            status_map = {
                'pending': TaskStatus.PENDING,
                'in_progress': TaskStatus.IN_PROGRESS,
                'completed': TaskStatus.COMPLETED,
                'failed': TaskStatus.FAILED
            }
            
            if request.status in status_map:
                todo_manager.update_task_status(task_id, status_map[request.status])
                return {"success": True, "message": f"Task {task_id} updated to {request.status}"}
            else:
                raise HTTPException(status_code=400, detail="Invalid status")
        else:
            raise HTTPException(status_code=503, detail="Todo manager not available")
            
    except Exception as e:
        print(f"Task update error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/rag/stats")
async def get_rag_stats_endpoint():
    """Get RAG system statistics"""
    try:
        result = get_rag_stats()
        return result
        
    except Exception as e:
        print(f"RAG stats error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/rag/search")
async def search_history(request: SearchRequest):
    """Search chat history"""
    try:
        result = search_chat_history(request.query)
        return result
        
    except Exception as e:
        print(f"History search error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/history")
async def get_history():
    """Get local chat history"""
    return {"messages": chat_history}


@app.get('/history/mode/{mode}')
async def get_history_by_mode(mode: str):
    """Return chat history filtered by mode (ask or agent)"""
    try:
        filtered = [m for m in chat_history if m.get('mode') == mode]
        return { 'messages': filtered }
    except Exception as e:
        print(f"History by mode error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/history")
async def clear_history():
    """Clear local chat history"""
    global chat_history
    chat_history = []
    return {"message": "Local history cleared"}




@app.post("/execute-command")
async def execute_confirmed_command(request: ConfirmationRequest):
    """Execute a command after user confirmation (legacy endpoint)"""
    try:
        if not request.confirmed:
            return {"response": "Command execution cancelled by user"}
        
        result = execute_command(request.command)
        
        output = f"Command: {request.command}\n\n"
        if result["success"]:
            output += f"Output:\n{result['output']}"
            if result.get('error'):
                output += f"\nWarnings:\n{result['error']}"
        else:
            output += f"Error:\n{result.get('error', 'Unknown error')}"
        
        return {"response": output}
        
    except Exception as e:
        print(f"Command execution error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/status")
async def get_status():
    """Get comprehensive system status"""
    api_status = False
    try:
        api_result = test_api_connection()
        api_status = api_result.get("status") == "success"
    except:
        pass
    
    # Get todo stats
    todo_stats = {}
    try:
        if todo_manager:
            todo_stats = get_todo_status()
    except:
        pass
    
    # Get RAG stats  
    rag_stats = {}
    try:
        if rag_system:
            rag_result = get_rag_stats()
            rag_stats = rag_result.get('stats', {})
    except:
        pass
    
    return {
        "core_systems": {
            "rag_system": rag_system is not None,
            "todo_manager": todo_manager is not None,
            "security_manager": security_manager is not None
        },
        "api_connection": api_status,
        "local_messages": len(chat_history),
        "todo_stats": todo_stats,
        "rag_stats": rag_stats,
        "timestamp": datetime.now().isoformat(),
        "version": "2.0.0"
    }

# Development endpoints
@app.get("/dev/modules")
async def check_modules():
    """Development endpoint to check module loading"""
    modules = {
        "config": "config" in sys.modules,
        "rag_system": "rag_system" in sys.modules,
        "todo_manager": "todo_manager" in sys.modules,
        "security_manager": "security_manager" in sys.modules
    }
    
    instances = {
        "rag_system": rag_system is not None,
        "todo_manager": todo_manager is not None,
        "security_manager": security_manager is not None
    }
    
    return {
        "modules_loaded": modules,
        "instances_created": instances,
        "all_systems_ready": all(instances.values())
    }

if __name__ == "__main__":
    print(" Starting CYART Backend Server - Enhanced Version...")
    print(" Core modules: Todo Management, Security Analysis, RAG System")
    uvicorn.run(
        app, 
        host="127.0.0.1", 
        port=8000, 
        log_level="info"
    )
