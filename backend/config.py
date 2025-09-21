import concurrent.futures
def daily_routine_tasks() -> list:
    """Return a comprehensive daily VAPT checklist as agent todos."""
    return [
        {"id": 1, "task": "Network/Port Scan", "command": "nmap -sV -p- localhost", "completed": False},
        {"id": 2, "task": "Check Running Services", "command": "ps aux", "completed": False},
        {"id": 3, "task": "Audit System Files", "command": "ls -la /etc /var/log | head -50", "completed": False},
        {"id": 4, "task": "Detect Suspicious Processes", "command": "ps aux | grep -E 'nc|netcat|python|perl|bash|sh'", "completed": False},
        {"id": 5, "task": "Review Recent Downloads", "command": "ls -lt ~/Downloads | head -20", "completed": False},
        {"id": 6, "task": "Check for Known Attacks", "command": "grep -i 'attack\|exploit\|malware' /var/log/* 2>/dev/null | head -20", "completed": False},
        {"id": 7, "task": "Disk Usage Overview", "command": "df -h", "completed": False},
        {"id": 8, "task": "Memory Usage Overview", "command": "free -h", "completed": False},
    {"id": 9, "task": "System Info", "command": "uname -a && lsb_release -a", "completed": False},
    # Additional daily checks added: nmap full service scan and auth.log brute-force audit
    {"id": 10, "task": "Full local service enumeration (nmap)", "command": "nmap -sV -p- localhost", "completed": False},
    {"id": 11, "task": "Audit authentication log for brute-force indicators", "command": "grep -Ei 'failed password|authentication failure|invalid user' /var/log/auth.log 2>/dev/null | tail -n 200", "completed": False},
    {"id": 12, "task": "Aggregate failed auth attempts by source IP", "command": "grep -Ei 'failed password|authentication failure|invalid user' /var/log/auth.log 2>/dev/null | awk '{for(i=1;i<=NF;i++) if ($i ~ /([0-9]{1,3}\.){3}[0-9]{1,3}/) print $i}' | sort | uniq -c | sort -nr | head -20", "completed": False}
    ]
def execute_agent_plan_parallel(todos, max_retries=1, context=None):
    """Execute agent todo list in parallel for independent tasks."""
    results = [None] * len(todos)
    context = context or {}
    def run_step(idx, todo):
        step_result = None
        attempts = 0
        while attempts <= max_retries:
            attempts += 1
            step_result = execute_command(todo['command'])
            if step_result.get('success'):
                break
        analysis = interpret_command_output(todo['command'], step_result.get('output', ''))
        # If no rule-based analysis, use AI to generate one
        if not analysis and step_result.get('output', '').strip():
            ai_prompt = f"A command was executed: {todo['command']}\nThe output was:\n{step_result.get('output', '')}\nPlease summarize and explain the result in simple terms."
            try:
                analysis = generate_response(ai_prompt, max_tokens=200)
            except Exception as e:
                analysis = None
        result = {
            'id': todo['id'],
            'task': todo['task'],
            'command': todo['command'],
            'success': step_result.get('success'),
            'output': step_result.get('output', ''),
            'error': step_result.get('error', ''),
            'analysis': analysis,
            'attempts': attempts
        }
        context[f'step_{todo["id"]}'] = result
        return idx, result
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(6, len(todos))) as executor:
        future_to_idx = {executor.submit(run_step, i, todo): i for i, todo in enumerate(todos)}
        for future in concurrent.futures.as_completed(future_to_idx):
            idx, result = future.result()
            results[idx] = result
    return results
import time
import copy
# config.py
"""
Enhanced CYART Backend Configuration with Core Functionalities
Includes: Todo Management, Security Analysis, RAG System, Command Execution
"""
import subprocess
import os
import re
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
import google.generativeai as genai

# Import our core modules
try:
    from todo_manager import TodoManager, TaskPriority, TaskStatus
    from security_manager import SecurityManager, RiskLevel
    from rag_system import RAGChatHistory
    print("All core modules imported successfully!")
except ImportError as e:
    print(f"Error importing core modules: {e}")
    # Create fallback classes
    class TodoManager:
        def __init__(self): pass
    class SecurityManager:
        def __init__(self): pass
    class RAGChatHistory:
        def __init__(self): pass

# Initialize core systems
todo_manager = TodoManager()
security_manager = SecurityManager()
rag_history = RAGChatHistory()

# API Configuration
genai.configure(api_key="AIzaSyD5fs5IcbPTAbvaW63czR8Aq8pmY_POkhw")

# Timeouts (seconds)
DEFAULT_TIMEOUT = 30
LONG_RUNNING_TIMEOUT = 300  # for network scans and security tools (5 minutes)
VERY_LONG_TIMEOUT = 1800  # for extremely long tasks like full system scans (30 minutes)

def get_timeout_for_command(cmd: str) -> int:
    """Return an appropriate timeout for a given command string."""
    if not cmd:
        return DEFAULT_TIMEOUT
    lower = cmd.lower()
    
    # Extremely long-running tools that need more than 5 minutes
    very_long_tools = [
        "nmap -p-", "nmap.*-p-", "masscan.*-p1-65535", "nuclei -l",
        "hashcat", "john", "aircrack-ng", "reaver",
        "openvas", "nessus", "lynis --full", "chkrootkit", "rkhunter",
        "find /", "updatedb", "grep -r /"
    ]
    
    # Regular long-running security tools and system utilities  
    long_tools = [
        "nmap", "masscan", "nikto", "gobuster", "wpscan", "sqlmap", 
        "hydra", "medusa", "dirb", "dirbuster", "wfuzz", "ffuf", "feroxbuster",
        "nuclei", "metasploit", "msfconsole", "burpsuite",
        "tcpdump", "wireshark", "tshark", "ngrep",
        "ping -c", "traceroute", "mtr", "dig", "host",
        "wget", "curl", "rsync", "scp", "ssh", "sftp",
        "locate", "grep -r"
    ]
    
    # Check for very long tools first
    import re
    for tool_pattern in very_long_tools:
        if re.search(tool_pattern, lower):
            return VERY_LONG_TIMEOUT
    
    # Check for regular long tools
    if any(tool in lower for tool in long_tools):
        return LONG_RUNNING_TIMEOUT
        
    return DEFAULT_TIMEOUT

def test_api_connection():
    """Test Gemini API connection"""
    try:
        model = genai.GenerativeModel('gemini-pro')
        response = model.generate_content("Test connection")
        return {"status": "success", "message": "API connection successful"}
    except Exception as e:
        return {"status": "error", "message": f"API connection failed: {str(e)}"}

def generate_response(prompt, mode="agent"):
    """Generate AI response with enhanced context and functionality"""
    try:
        # Get context from RAG system
        context = ""
        if rag_history:
            try:
                context = rag_history.get_context_for_prompt(prompt, mode)
            except Exception as e:
                print(f"RAG context error: {e}")
        
        # Enhanced prompt with CYART personality and context
        enhanced_prompt = f"""You are CYART, an advanced AI cybersecurity terminal assistant. You are helpful, conversational, and remember context.

MODE: {mode.upper()}
CONTEXT: {context}

Current Request: {prompt}

Instructions based on mode:
- AGENT mode: Create actionable task plans, suggest commands, be proactive
- ASK mode: Be conversational, answer questions, provide explanations

Respond naturally and helpfully. If asked to create tasks or commands, be specific and practical.
"""

        model = genai.GenerativeModel('gemini-pro')
        response = model.generate_content(enhanced_prompt)
        
        if response and response.text:
            return response.text.strip()
        else:
            return "I apologize, but I couldn't generate a response. Please try again."
            
    except Exception as e:
        error_msg = f"API Error: {str(e)}"
        print(error_msg)
        return error_msg

def execute_command(command):
    """Enhanced command execution with security analysis and context tracking"""
    try:
        # Security analysis
        security_analysis = security_manager.analyze_command(command)
        
        if security_analysis['requires_approval']:
            return {
                'success': False,
                'output': '',
                'error': f"Command requires approval. Risk: {security_analysis['risk_level'].value.upper()}",
                'needs_approval': True,
                'security_info': security_analysis
            }
        
        # Handle compound commands (&&, ||, ;)
        if any(op in command for op in ['&&', '||', ';']):
            return execute_compound_command(command)
        
        # Execute single command
            from tools.agent_api import run_tool, list_tools

            """Dispatch command to the appropriate tool if available, else fallback to shell."""
            cmd_lower = command.strip().lower()
            if cmd_lower.startswith('nmap'):
                # Parse target and options
                parts = command.split()
                target = 'localhost'
                options = '-sV -p-'
                extra = ''
                for i, part in enumerate(parts):
                    if part == 'nmap':
                        continue
                    elif part.startswith('-'):
                        options = ' '.join(parts[i:])
                        break
                    else:
                        target = part
                return run_tool('nmap', target, options, extra)
            elif cmd_lower.startswith('ps'):
                options = command[len('ps'):].strip() or 'aux'
                return run_tool('ps', options)
            elif cmd_lower.startswith('ls'):
                # Parse path and options
                tokens = command.split()
                options = '-la'
                path = '.'
                for t in tokens[1:]:
                    if t.startswith('-'):
                        options = t
                    else:
                        path = t
                return run_tool('ls', path, options)
            # Fallback to shell
            import subprocess
            try:
                result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=30)
                return {
                    'success': result.returncode == 0,
                    'output': result.stdout,
                    'error': result.stderr,
                    'command': command,
                    'return_code': result.returncode
                }
            except Exception as e:
                return {
                    'success': False,
                    'output': '',
                    'error': str(e),
                    'command': command,
                    'return_code': -1
                }
        
        # Generate conversational response about the output
        output_analysis = ""
        if result.stdout.strip():
            try:
                analysis_prompt = f"""Briefly analyze this command output in 1-2 sentences:
Command: {command}
Output: {result.stdout.strip()[:500]}
Provide a helpful, conversational summary."""
                
                output_analysis = generate_response(analysis_prompt, mode="analysis")
            except:
                output_analysis = "Command executed successfully."
        
        return {
            'success': result.returncode == 0,
            'output': result.stdout.strip(),
            'error': result.stderr.strip() if result.stderr else None,
            'analysis': output_analysis,
            'returncode': result.returncode
        }
        
    except subprocess.TimeoutExpired as te:
        # Try to extract timeout value if available
        used_timeout = None
        try:
            used_timeout = int(str(te).split('timeout=')[-1].split(')')[0])
        except Exception:
            used_timeout = None

        msg = 'Command execution timed out'
        if used_timeout:
            msg += f' after {used_timeout} seconds'
        else:
            msg += '.'
        msg += ' Consider running the command manually or increasing the timeout for long-running scans.'

        return {
            'success': False,
            'output': '',
            'error': msg
        }
    except Exception as e:
        return {
            'success': False,
            'output': '',
            'error': f'Execution error: {str(e)}'
        }

def execute_compound_command(command):
    """Execute compound commands with proper handling"""
    try:
        # For && commands, execute sequentially and stop on failure
        if '&&' in command:
            commands = [cmd.strip() for cmd in command.split('&&')]
            outputs = []
            current_dir = os.path.expanduser("~")
            
            for cmd in commands:
                # Handle cd commands specially
                if cmd.startswith('cd '):
                    try:
                        path = cmd[3:].strip()
                        path = os.path.expanduser(path)
                        if os.path.isdir(path):
                            current_dir = path
                            outputs.append(f"Changed directory to: {path}")
                        else:
                            return {
                                'success': False,
                                'output': '\n'.join(outputs),
                                'error': f'Directory not found: {path}'
                            }
                    except Exception as e:
                        return {
                            'success': False,
                            'output': '\n'.join(outputs),
                            'error': f'Directory change failed: {str(e)}'
                        }
                else:
                    # Execute regular command
                    timeout = get_timeout_for_command(cmd)
                    result = subprocess.run(
                        cmd,
                        shell=True,
                        capture_output=True,
                        text=True,
                        timeout=timeout,
                        cwd=current_dir
                    )
                    
                    if result.returncode != 0:
                        return {
                            'success': False,
                            'output': '\n'.join(outputs),
                            'error': result.stderr.strip() or f'Command failed: {cmd}'
                        }
                    
                    if result.stdout.strip():
                        outputs.append(result.stdout.strip())
            
            return {
                'success': True,
                'output': '\n'.join(outputs),
                'error': None
            }
        else:
            # For other operators, use regular execution
            return execute_command_simple(command)
            
    except Exception as e:
        return {
            'success': False,
            'output': '',
            'error': f'Compound command error: {str(e)}'
        }

def execute_command_simple(command):
    """Simple command execution"""
    try:
        timeout = get_timeout_for_command(command)
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=os.path.expanduser("~")
        )
        
        return {
            'success': result.returncode == 0,
            'output': result.stdout.strip(),
            'error': result.stderr.strip() if result.stderr else None,
            'returncode': result.returncode
        }
    except Exception as e:
        return {
            'success': False,
            'output': '',
            'error': str(e)
        }

def create_todo_list(user_request: str, mode: str = "agent"):
    """Create intelligent todo list from user request"""
    try:
        # Get context from RAG
        context = ""
        if rag_history:
            context = rag_history.get_context_for_prompt(user_request, mode)
        
        # Enhanced prompt for task creation
        prompt = f"""You are CYART, an AI agent that creates detailed step-by-step task plans. 

CONTEXT: {context}
USER REQUEST: "{user_request}"

Create a detailed task plan with specific Linux commands. Be practical and thorough.

RESPOND WITH ONLY VALID JSON ARRAY:
[
  {{
    "description": "Clear description of what this step accomplishes",
    "command": "Specific Linux command to execute (null if manual task)",
    "priority": "LOW|MEDIUM|HIGH|CRITICAL",
    "requires_approval": false
  }}
]

For common requests:
- File operations: Use ls, find, grep, etc.
- System info: Use ps, df, free, uname, etc. 
- Network: Use netstat, ss, ping, etc.
- Security: Use systemctl, ps aux, ss -tuln, etc.

USER REQUEST: "{user_request}"
Generate task plan:"""

        response = generate_response(prompt, mode)
        
        # Parse JSON response
        try:
            import json
            # Clean up response
            response_clean = response.strip()
            
            # Extract JSON array
            json_start = response_clean.find('[')
            json_end = response_clean.rfind(']') + 1
            
            if json_start != -1 and json_end > json_start:
                json_str = response_clean[json_start:json_end]
                tasks_data = json.loads(json_str)
                
                # Create tasks in todo manager
                created_tasks = []
                for task_data in tasks_data:
                    if isinstance(task_data, dict) and "description" in task_data:
                        priority_map = {
                            "LOW": TaskPriority.LOW,
                            "MEDIUM": TaskPriority.MEDIUM,
                            "HIGH": TaskPriority.HIGH,
                            "CRITICAL": TaskPriority.CRITICAL
                        }
                        
                        # Security analysis for command
                        risk_level = "LOW"
                        if task_data.get("command"):
                            security_analysis = security_manager.analyze_command(task_data["command"])
                            risk_level = security_analysis["risk_level"].value
                        
                        task = todo_manager.create_task(
                            description=task_data["description"],
                            command=task_data.get("command"),
                            priority=priority_map.get(task_data.get("priority", "MEDIUM"), TaskPriority.MEDIUM),
                            requires_approval=task_data.get("requires_approval", False),
                            risk_level=risk_level
                        )
                        created_tasks.append(task.id)
                
                return {
                    'success': True,
                    'tasks': created_tasks,
                    'count': len(created_tasks),
                    'message': f'Created {len(created_tasks)} tasks for: {user_request}'
                }
            else:
                raise ValueError("No valid JSON array found")
                
        except (json.JSONDecodeError, ValueError) as e:
            # Fallback: create simple tasks
            fallback_tasks = create_fallback_tasks(user_request)
            return {
                'success': True,
                'tasks': fallback_tasks,
                'count': len(fallback_tasks),
                'message': f'Created {len(fallback_tasks)} fallback tasks'
            }
            
    except Exception as e:
        return {
            'success': False,
            'error': f'Todo creation error: {str(e)}',
            'tasks': []
        }

def create_fallback_tasks(user_request: str) -> List[str]:
    """Create fallback tasks when AI parsing fails"""
    input_lower = user_request.lower()
    tasks = []
    
    # Intelligent fallback based on request content
    if any(word in input_lower for word in ["download", "file", "folder", "list"]):
        if "download" in input_lower:
            task1 = todo_manager.create_task(
                description="List Downloads directory contents",
                command="ls -la ~/Downloads",
                priority=TaskPriority.LOW
            )
            task2 = todo_manager.create_task(
                description="Show Downloads directory size",
                command="du -sh ~/Downloads",
                priority=TaskPriority.LOW
            )
            tasks = [task1.id, task2.id]
        else:
            task = todo_manager.create_task(
                description=f"Execute request: {user_request}",
                command="pwd && ls -la",
                priority=TaskPriority.MEDIUM
            )
            tasks = [task.id]
    elif any(word in input_lower for word in ["system", "info", "status"]):
        task1 = todo_manager.create_task(
            description="Show system information",
            command="uname -a",
            priority=TaskPriority.LOW
        )
        task2 = todo_manager.create_task(
            description="Show system uptime",
            command="uptime",
            priority=TaskPriority.LOW
        )
        tasks = [task1.id, task2.id]
    else:
        # Generic task
        task = todo_manager.create_task(
            description=f"Handle request: {user_request}",
            command=None,
            priority=TaskPriority.MEDIUM,
            requires_approval=True
        )
        tasks = [task.id]
    
    return tasks

def get_todo_status():
    """Get current todo status"""
    try:
        summary = todo_manager.get_task_summary()
        tasks = todo_manager.get_all_tasks()
        
        return {
            'success': True,
            'summary': summary,
            'tasks': [
                {
                    'id': task.id,
                    'description': task.description,
                    'command': task.command,
                    'status': task.status.value,
                    'priority': task.priority.value,
                    'created_at': task.created_at
                }
                for task in tasks[-10:]  # Last 10 tasks
            ]
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

def execute_todo_tasks():
    """Execute pending todo tasks"""
    try:
        pending_tasks = todo_manager.get_pending_tasks()
        
        if not pending_tasks:
            return {
                'success': True,
                'message': 'No pending tasks to execute',
                'executed': 0
            }
        
        executed_count = 0
        results = []
        
        for task in pending_tasks:
            if task.command and not task.requires_approval:
                # Update status to in progress
                todo_manager.update_task_status(task.id, TaskStatus.IN_PROGRESS)
                
                # Execute command
                result = execute_command(task.command)
                
                if result['success']:
                    todo_manager.update_task_status(
                        task.id, 
                        TaskStatus.COMPLETED,
                        output=result.get('output'),
                        error=result.get('error')
                    )
                    executed_count += 1
                else:
                    todo_manager.update_task_status(
                        task.id,
                        TaskStatus.FAILED,
                        error=result.get('error')
                    )
                
                results.append({
                    'task_id': task.id,
                    'description': task.description,
                    'success': result['success'],
                    'output': result.get('output', ''),
                    'error': result.get('error')
                })
        
        return {
            'success': True,
            'executed': executed_count,
            'results': results,
            'message': f'Executed {executed_count} tasks successfully'
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

def get_rag_stats():
    """Get RAG system statistics"""
    try:
        if rag_history:
            return {
                'success': True,
                'stats': rag_history.get_stats()
            }
        else:
            return {
                'success': False,
                'error': 'RAG system not available'
            }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

def search_chat_history(query: str):
    """Search chat history"""
    try:
        if rag_history:
            results = rag_history.search_messages(query, limit=10)
            return {
                'success': True,
                'results': results,
                'count': len(results)
            }
        else:
            return {
                'success': False,
                'error': 'RAG system not available'
            }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

def add_chat_message(sender: str, message: str, message_type: str, mode: str, session_id: str):
    """Add message to chat history"""
    try:
        if rag_history:
            rag_history.add_message(sender, message, message_type, mode, session_id)
            return {'success': True}
        else:
            return {'success': False, 'error': 'RAG system not available'}
    except Exception as e:
        return {'success': False, 'error': str(e)}

def analyze_command_security(command: str):
    """Analyze command security"""
    try:
        analysis = security_manager.analyze_command(command)
        return {
            'success': True,
            'analysis': {
                'risk_level': analysis['risk_level'].value,
                'requires_approval': analysis['requires_approval'],
                'warnings': analysis['warnings'],
                'explanation': analysis['explanation'],
                'category': analysis['category']
            }
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

import os
import subprocess
import json
import re
import time
from typing import Optional, Dict, List, Tuple
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Gemini API configuration
GEMINI_API_KEY = os.getenv('GENAI_API_KEY', 'AIzaSyD5fs5IcbPTAbvaW63czR8Aq8pmY_POkhw')
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"

# Dangerous commands that require confirmation
DANGEROUS_COMMANDS = [
    'rm', 'rmdir', 'dd', 'mkfs', 'fdisk', 'parted', 'chmod 777', 'chown',
    'kill', 'killall', 'pkill', 'systemctl stop', 'systemctl disable',
    'iptables -F', 'ufw disable', 'passwd', 'userdel', 'groupdel',
    'mount', 'umount', 'format', 'del', 'rd', 'format c:', 'deltree'
]

# Current working directory tracking
CURRENT_DIRECTORY = os.path.expanduser("~")

def is_dangerous_command(command: str) -> Tuple[bool, str]:
    """Check if command is dangerous and return explanation"""
    command_lower = command.lower().strip()
    
    for dangerous in DANGEROUS_COMMANDS:
        if dangerous in command_lower:
            explanations = {
                'rm': "This command will permanently delete files/directories",
                'chmod 777': "This gives full permissions to everyone (security risk)",
                'chown': "This changes file ownership (can affect system security)",
                'dd': "This can overwrite entire disks/partitions (data loss risk)",
                'mkfs': "This formats filesystems (complete data loss)",
                'kill': "This terminates processes (can crash system)",
                'iptables -F': "This flushes firewall rules (removes security)",
                'passwd': "This changes user passwords",
                'userdel': "This deletes user accounts",
                'mount': "This mounts filesystems (can affect system stability)"
            }
            
            explanation = explanations.get(dangerous, f"This command ({dangerous}) can affect system security/stability")
            return True, explanation
    
    return False, ""

def execute_command(command: str, directory: str = None) -> Dict:
    """Execute a terminal command with enhanced context awareness"""
    global CURRENT_DIRECTORY
    
    try:
        # Change directory if specified or use current tracked directory
        work_dir = directory or CURRENT_DIRECTORY
        
        # Handle compound commands with && properly
        if '&&' in command:
            # Split compound commands and execute sequentially
            parts = [part.strip() for part in command.split('&&')]
            all_output = []
            all_errors = []
            
            for part in parts:
                if part.strip().startswith('cd '):
                    # Handle cd command specially
                    new_dir = part.strip()[3:].strip()
                    if new_dir == '~':
                        new_dir = os.path.expanduser("~")
                    elif new_dir.startswith('~/'):
                        new_dir = os.path.expanduser(new_dir)
                    elif not os.path.isabs(new_dir):
                        new_dir = os.path.join(work_dir, new_dir)
                    
                    if os.path.exists(new_dir) and os.path.isdir(new_dir):
                        CURRENT_DIRECTORY = os.path.abspath(new_dir)
                        work_dir = CURRENT_DIRECTORY
                        all_output.append(f"Changed directory to: {CURRENT_DIRECTORY}")
                    else:
                        return {
                            "success": False,
                            "output": "",
                            "error": f"Directory not found: {new_dir}",
                            "return_code": 1,
                            "command": command,
                            "directory": work_dir
                        }
                else:
                    # Execute other commands in current working directory
                    result = subprocess.run(
                        part, 
                        shell=True, 
                        capture_output=True, 
                        text=True, 
                        timeout=30,
                        cwd=work_dir
                    )
                    
                    if result.stdout:
                        all_output.append(result.stdout)
                    if result.stderr:
                        all_errors.append(result.stderr)
                    
                    if result.returncode != 0:
                        return {
                            "success": False,
                            "output": '\n'.join(all_output),
                            "error": '\n'.join(all_errors),
                            "return_code": result.returncode,
                            "command": command,
                            "directory": work_dir
                        }
            
            return {
                "success": True,
                "output": '\n'.join(all_output),
                "error": '\n'.join(all_errors),
                "return_code": 0,
                "command": command,
                "directory": work_dir
            }
        
        # Handle simple cd command
        elif command.strip().startswith('cd '):
            new_dir = command.strip()[3:].strip()
            if new_dir == '~':
                new_dir = os.path.expanduser("~")
            elif new_dir.startswith('~/'):
                new_dir = os.path.expanduser(new_dir)
            elif not os.path.isabs(new_dir):
                new_dir = os.path.join(work_dir, new_dir)
            
            if os.path.exists(new_dir) and os.path.isdir(new_dir):
                CURRENT_DIRECTORY = os.path.abspath(new_dir)
                # Also run ls after changing directory to show contents
                ls_result = subprocess.run(
                    "ls -la", 
                    shell=True, 
                    capture_output=True, 
                    text=True, 
                    cwd=CURRENT_DIRECTORY
                )
                return {
                    "success": True,
                    "output": f"Changed directory to: {CURRENT_DIRECTORY}\n\n{ls_result.stdout}",
                    "error": ls_result.stderr if ls_result.stderr else "",
                    "return_code": 0,
                    "command": command,
                    "directory": CURRENT_DIRECTORY
                }
            else:
                return {
                    "success": False,
                    "output": "",
                    "error": f"Directory not found: {new_dir}",
                    "return_code": 1,
                    "command": command,
                    "directory": work_dir
                }
        
        # Execute command in the current directory
        result = subprocess.run(
            command, 
            shell=True, 
            capture_output=True, 
            text=True, 
            timeout=30,
            cwd=work_dir
        )
        
        return {
            "success": result.returncode == 0,
            "output": result.stdout,
            "error": result.stderr,
            "return_code": result.returncode,
            "command": command,
            "directory": work_dir
        }
        
    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "output": "",
            "error": "Command timed out after 30 seconds",
            "return_code": -1,
            "command": command,
            "directory": work_dir
        }
    except Exception as e:
        return {
            "success": False,
            "output": "",
            "error": str(e),
            "return_code": -1,
            "command": command,
            "directory": work_dir
        }

def parse_vapt_command(user_input: str) -> str:
    """Parse user input as a professional VAPT engineer with context awareness"""
    
    input_lower = user_input.lower().strip()
    
    # Keep only the most basic, reliable commands hardcoded
    # Everything else goes to AI for intelligent parsing
    if input_lower in ["pwd", "whoami", "ls", "ls -la"]:
        return input_lower
    elif input_lower == "where am i" or input_lower == "current directory":
        return "pwd"
    elif input_lower == "list files" or input_lower == "show files":
        return "ls -la"
    else:
        # Use AI for all other requests to make it more intelligent and adaptive
        return ai_parse_vapt_command(user_input)

def ai_parse_vapt_command(user_input: str) -> str:
    """Use AI to parse complex VAPT commands with professional context"""
    
    prompt = f"""
You are CYART, a professional VAPT (Vulnerability Assessment and Penetration Testing) engineer.
Convert this user request into appropriate Linux terminal commands.

🔒 STRICT VAPT PERSONA RULES (enforce always):
1. Security-focused: Prioritize information gathering and analysis
2. Service discovery: For "open ports", "services", "listening services" -> use `nmap -sV -p- <target>`
3. Default target: If no target specified for network scans -> use `localhost`
4. Professional methodology: Use systematic approach with proper flags
5. Safety first: No destructive commands unless explicitly requested
6. Real commands only: No mock output, no explanations in the command

COMMAND PREFERENCES (by category):
• Network/Services: nmap, ss, netstat, ping, traceroute, dig
• System Info: uname, lsb_release, uptime, lscpu, free, df
• Processes: ps, top, systemctl, pgrep
• Files: ls, find, locate, file, stat, head, tail, cat
• Security: nmap, ss -tulnp, ps aux, cat /etc/passwd

USER REQUEST: "{user_input}"

RESPOND WITH: Only the command(s), one per line. No explanations or formatting.

Examples:
"check what services are running" -> nmap -sV -p- localhost
"show me downloads folder" -> cd ~/Downloads && ls -la
"system information" -> uname -a && lsb_release -a && uptime
"running processes" -> ps aux
"check open ports" -> nmap -sV -p- localhost

Your command for "{user_input}":"""

    try:
        response = make_ai_request(prompt)
        command = response.strip()
        
        # Clean up the response
        command = re.sub(r'^```.*\n?', '', command)
        command = re.sub(r'\n?```$', '', command)
        
        # Take only the first line if multiple commands
        if '\n' in command:
            command = command.split('\n')[0]
            
        return command.strip()
    except Exception as e:
        return f"echo 'Error parsing VAPT command: {e}'"

def execute_agent_plan(todos, max_retries=2, context=None):
    """Execute agent todo list step-by-step with retries, error handling, and context/history tracking."""
    results = []
    context = context or {}
    for todo in todos:
        step_result = None
        attempts = 0
        while attempts <= max_retries:
            attempts += 1
            step_result = execute_command(todo['command'])
            # If success, break; else retry
            if step_result.get('success'):
                break
            time.sleep(1)  # brief pause before retry
        # Analyze result
        analysis = interpret_command_output(todo['command'], step_result.get('output', ''))
        # Store result with context
        results.append({
            'id': todo['id'],
            'task': todo['task'],
            'command': todo['command'],
            'success': step_result.get('success'),
            'output': step_result.get('output', ''),
            'error': step_result.get('error', ''),
            'analysis': analysis,
            'attempts': attempts
        })
        # Update context/history for next step
        context[f'step_{todo["id"]}'] = copy.deepcopy(step_result)
    return results
    
def create_agent_todos(user_input: str) -> List[Dict]:
    """Create professional todo list for agent mode with enhanced intelligence"""
    
    # Analyze the user input to determine the type of task
    input_lower = user_input.lower()
    
    # Template-based approach for common tasks with AI enhancement
    if any(keyword in input_lower for keyword in ["scan", "network", "port", "service"]):
        task_type = "network_analysis"
    elif any(keyword in input_lower for keyword in ["vulnerability", "vuln", "security", "pentest"]):
        task_type = "security_assessment" 
    elif any(keyword in input_lower for keyword in ["system", "info", "details", "hardware"]):
        task_type = "system_analysis"
    elif any(keyword in input_lower for keyword in ["file", "directory", "search", "find"]):
        task_type = "file_analysis"
    elif any(keyword in input_lower for keyword in ["process", "service", "daemon", "running"]):
        task_type = "process_analysis"
    else:
        task_type = "general_analysis"

    prompt = f"""
You are CYART, a professional VAPT engineer AI. Create a comprehensive action plan for this cybersecurity task.

Task: "{user_input}"
Task Type: {task_type}

Generate a detailed execution plan with specific commands. Focus on:
- Professional methodology
- Information gathering
- Security analysis  
- Systematic approach
- Safe reconnaissance

Create JSON array with 3-7 specific tasks. Each task should have:
- Professional description
- Appropriate Linux/security command
- Clear objective

Example format:
[
  {{"id": 1, "task": "Initial system reconnaissance", "command": "uname -a && whoami && pwd", "completed": false}},
  {{"id": 2, "task": "Network interface analysis", "command": "ip addr show && ss -tuln", "completed": false}},
  {{"id": 3, "task": "Service enumeration", "command": "nmap -sV -p- localhost", "completed": false}}
]

For {task_type} tasks, prioritize:
- Network Analysis: Interface check, port scanning, service enumeration, connectivity tests
- Security Assessment: Initial recon, service analysis, vulnerability identification, reporting
- System Analysis: Hardware info, OS details, installed software, configurations
- File Analysis: Location mapping, permission analysis, content examination, metadata
- Process Analysis: Running services, resource usage, security context, dependencies
- General Analysis: Contextual approach based on specific request

Generate professional VAPT methodology for: "{user_input}"
JSON Array:"""

    try:
        response = make_ai_request(prompt)
        # Clean response
        response = response.strip()
        if response.startswith('```'):
            response = re.sub(r'^```json\n?', '', response)
            response = re.sub(r'\n?```$', '', response)
        
        todos = json.loads(response)
        if isinstance(todos, list) and len(todos) > 0:
            # Validate and enhance todos
            validated_todos = []
            for i, todo in enumerate(todos[:7]):  # Limit to 7 tasks max
                if isinstance(todo, dict) and 'task' in todo:
                    validated_todo = {
                        "id": i + 1,
                        "task": todo.get('task', f'Task {i+1}'),
                        "command": todo.get('command', 'echo "No command specified"'),
                        "completed": False
                    }
                    validated_todos.append(validated_todo)
            
            if validated_todos:
                return validated_todos
                
    except Exception as e:
        print(f"AI todo generation error: {e}")
    
    # Fallback: Create intelligent todo based on task type
    return create_fallback_todos(user_input, task_type)

def create_fallback_todos(user_input: str, task_type: str) -> List[Dict]:
    """Create intelligent fallback todos based on task type"""
    
    fallback_templates = {
        "network_analysis": [
            {"task": "Check network interfaces", "command": "ip addr show"},
            {"task": "Analyze active connections", "command": "ss -tuln"},
            {"task": "Scan local services", "command": "nmap -sV -p- localhost"},
            {"task": "Test network connectivity", "command": "ping -c 4 8.8.8.8"}
        ],
        "security_assessment": [
            {"task": "System reconnaissance", "command": "uname -a && cat /etc/os-release"},
            {"task": "Service enumeration", "command": "systemctl list-units --type=service --state=running"},
            {"task": "Port scan analysis", "command": "nmap -sV -p- localhost"},
            {"task": "Security configuration review", "command": "cat /etc/passwd | head -10"}
        ],
        "system_analysis": [
            {"task": "System information gathering", "command": "uname -a"},
            {"task": "Hardware specifications", "command": "lscpu && free -h"},
            {"task": "Disk usage analysis", "command": "df -h && lsblk"},
            {"task": "Running processes review", "command": "ps aux | head -20"}
        ],
        "file_analysis": [
            {"task": "Current directory analysis", "command": "pwd && ls -la"},
            {"task": "File system exploration", "command": "find . -type f -name '*' | head -20"},
            {"task": "File permissions review", "command": "ls -la | head -10"},
            {"task": "Directory structure mapping", "command": "tree -L 2 || ls -la"}
        ],
        "process_analysis": [
            {"task": "Active process enumeration", "command": "ps aux"},
            {"task": "System resource usage", "command": "top -b -n 1 | head -20"},
            {"task": "Service status check", "command": "systemctl list-units --type=service --state=running"},
            {"task": "Network process analysis", "command": "ss -tulnp"}
        ],
        "general_analysis": [
            {"task": "Initial system reconnaissance", "command": "whoami && pwd && uname -a"},
            {"task": "Current environment analysis", "command": "ls -la && df -h"},
            {"task": "Process and service review", "command": "ps aux | head -10"},
            {"task": "Network configuration check", "command": "ip addr show"}
        ]
    }
    
    template = fallback_templates.get(task_type, fallback_templates["general_analysis"])
    
    todos = []
    for i, item in enumerate(template[:5]):  # Limit to 5 tasks
        todos.append({
            "id": i + 1,
            "task": item["task"],
            "command": item["command"],
            "completed": False
        })
    
    return todos

def make_ai_request(prompt: str) -> str:
    """Make request to Gemini AI API"""
    
    if not GEMINI_API_KEY:
        return "echo 'No API key configured'"
    
    try:
        # Correct payload format for Gemini API
        payload = {
            "contents": [{
                "parts": [{"text": prompt}]
            }],
            "generationConfig": {
                "temperature": 0.1,
                "maxOutputTokens": 800
            }
        }
        
        curl_command = [
            'curl', '-s', '-X', 'POST',
            f'{GEMINI_API_URL}?key={GEMINI_API_KEY}',
            '-H', 'Content-Type: application/json',
            '-d', json.dumps(payload)
        ]
        
        result = subprocess.run(
            curl_command,
            capture_output=True,
            text=True,
            timeout=15
        )
        
        if result.returncode == 0:
            response_data = json.loads(result.stdout)
            
            if 'candidates' in response_data and response_data['candidates']:
                candidate = response_data['candidates'][0]
                if 'content' in candidate and 'parts' in candidate['content']:
                    return candidate['content']['parts'][0]['text'].strip()
            
            if 'error' in response_data:
                error_msg = response_data.get('error', {}).get('message', 'Unknown error')
                return f"echo 'AI API Error: {error_msg}'"
        
        return "echo 'Failed to get AI response'"
        
    except Exception as e:
        return f"echo 'AI request failed: {e}'"

def generate_response(user_input: str, mode: str = "ask") -> str:
    """Generate response based on mode: 'ask' or 'agent'"""
    global CURRENT_DIRECTORY
    
    if mode == "ask":
        # Single command execution with conversational AI
        command = parse_vapt_command(user_input)
        
        # Check if command is dangerous
        is_dangerous, explanation = is_dangerous_command(command)
        if is_dangerous:
            return json.dumps({
                "type": "confirmation_required",
                "command": command,
                "explanation": explanation,
                "message": f" SECURITY WARNING: {explanation}\n\nCommand: {command}\n\nDo you want to proceed?"
            })
        
        # Generate conversational introduction
        intro = generate_command_explanation(user_input, command)
        
        result = execute_command(command)
        
        # Build structured response for ask mode (no markdown/backticks)
        interpretation = interpret_command_output(command, result.get('output', ''))
        suggestion = get_error_suggestion(result.get('error', ''))

        response_payload = {
            "type": "ask_response",
            "introduction": intro.strip(),
            "command": command,
            "working_directory": result.get('directory', CURRENT_DIRECTORY),
            "success": bool(result.get('success', False)),
            "output": result.get('output', '').strip(),
            "error": result.get('error', '').strip(),
            "analysis": interpretation if interpretation else None,
            "suggestion": suggestion if suggestion else None,
        }

        return json.dumps(response_payload)
    
    elif mode == "agent":
        # Multi-task agent mode with todo list and robust execution (parallel)
        todos = create_agent_todos(user_input)
        intro = f"I'll help you with: **{user_input}**\n\nI've broken this down into {len(todos)} specific tasks:"
        agent_results = execute_agent_plan_parallel(todos)
        completed = sum(1 for r in agent_results if r['success'])
        failed = [r for r in agent_results if not r['success']]
        summary = f"Agent completed {completed}/{len(todos)} tasks successfully."
        if failed:
            summary += f"\nFailed tasks: {[f['id'] for f in failed]}"
        response_data = {
            "type": "agent_report",
            "introduction": intro,
            "task_description": user_input,
            "results": agent_results,
            "summary": summary,
            "total_tasks": len(todos),
            "completed_tasks": completed,
            "failed_tasks": [f['id'] for f in failed],
            "current_directory": CURRENT_DIRECTORY
        }
        return json.dumps(response_data)

    elif mode == "daily_routine":
        # Run the daily routine checklist in parallel and report
        todos = daily_routine_tasks()
        intro = "Daily VAPT Routine: Comprehensive system and security checkup."
        agent_results = execute_agent_plan_parallel(todos)
        completed = sum(1 for r in agent_results if r['success'])
        failed = [r for r in agent_results if not r['success']]
        summary = f"Daily routine completed {completed}/{len(todos)} tasks successfully."
        if failed:
            summary += f"\nFailed tasks: {[f['id'] for f in failed]}"
        response_data = {
            "type": "daily_report",
            "introduction": intro,
            "results": agent_results,
            "summary": summary,
            "total_tasks": len(todos),
            "completed_tasks": completed,
            "failed_tasks": [f['id'] for f in failed],
            "current_directory": CURRENT_DIRECTORY
        }
        return json.dumps(response_data)
    
    else:
        return " Invalid mode. Use 'ask' or 'agent'."

def generate_command_explanation(user_input: str, command: str) -> str:
    """Generate a conversational explanation of what the AI is doing"""
    input_lower = user_input.lower().strip()
    
    if "download" in input_lower and "files" in input_lower:
        return "I'll navigate to your Downloads folder and show you what files are there."
    elif "list files" in input_lower or "show files" in input_lower:
        return "Let me show you the files in the current directory."
    elif "system info" in input_lower:
        return "I'll gather comprehensive system information for you."
    elif "network" in input_lower:
        return "I'll check your network configuration and connections."
    elif "process" in input_lower:
        return "Let me show you the currently running processes on your system."
    elif "disk" in input_lower or "space" in input_lower:
        return "I'll check your disk usage and available storage space."
    elif "memory" in input_lower or "ram" in input_lower:
        return "Let me check your system's memory usage."
    else:
        return f"I understand you want to: {user_input}. Here's what I'll do:"

def interpret_command_output(command: str, output: str) -> str:
    """Provide AI interpretation of command output"""
    if not output.strip():
        return None
        
    command_lower = command.lower()
    
    if "ls" in command_lower:
        lines = output.strip().split('\n')
        if len(lines) > 1:
            files = [line for line in lines if line.strip() and not line.startswith('total')]
            return f"Found {len(files)} items in this directory. The listing shows file permissions, ownership, size, and modification dates."
        else:
            return "This directory appears to be empty or contains only hidden files."
    
    elif "df" in command_lower:
        return "This shows your filesystem usage. The 'Use%' column indicates how full each partition is."
    
    elif "free" in command_lower:
        return "This displays your system's memory usage. 'Available' shows memory that can be used by applications."
    
    elif "ps" in command_lower:
        lines = output.strip().split('\n')
        if len(lines) > 10:
            high_cpu_processes = []
            suspicious_processes = []
            
            # Skip the header line
            for line in lines[1:]:
                parts = line.split(None, 10)  # Split with limit to keep command intact
                if len(parts) >= 11:  # USER PID %CPU %MEM VSZ RSS TTY STAT START TIME COMMAND
                    try:
                        cpu_usage = float(parts[2])
                        command_text = parts[10].lower()
                        
                        # Check for high CPU usage
                        if cpu_usage > 5.0:
                            high_cpu_processes.append(f"{parts[0]}'s process {parts[10][:40]}... (PID:{parts[1]}) at {cpu_usage}% CPU")
                        
                        # Check for potentially suspicious processes
                        suspicious_keywords = ["crypto", "miner", "hidden", "backdoor", "remote", "suspicious"]
                        suspicious_paths = ["/tmp/", "/dev/shm/"]
                        
                        if any(keyword in command_text for keyword in suspicious_keywords) or \
                           any(path in command_text for path in suspicious_paths) or \
                           (command_text.startswith("/") and command_text.count("/") > 4 and ".." in command_text):
                            suspicious_processes.append(f"{parts[0]}'s process {parts[10][:40]}... (PID:{parts[1]})")
                    except (ValueError, IndexError):
                        continue
            
            result = f"Currently showing {len(lines)-1} running processes. "
            
            if high_cpu_processes:
                result += f"High CPU processes: {', '.join(high_cpu_processes[:3])}. "
            
            if suspicious_processes:
                result += f"Potentially suspicious: {', '.join(suspicious_processes)}. "
                result += "Further investigation recommended with 'netstat -tuln' and 'lsof -i'."
            else:
                result += "No obviously suspicious processes detected in initial scan."
            
            return result
        return f"Currently showing {len(lines)-1} running processes. The PID column shows process IDs."
    
    elif "uname" in command_lower:
        return "This shows your system information including kernel version and architecture."
    
    elif "netstat" in command_lower or "ss" in command_lower:
        lines = output.strip().split('\n')
        return f"Found {len(lines)-1} network connections. This shows active network sockets and listening services."
    
    return None

def get_error_suggestion(error: str) -> str:
    """Provide helpful suggestions for common errors"""
    error_lower = error.lower()
    
    if "permission denied" in error_lower:
        return "Try running the command with 'sudo' for elevated privileges, or check if you have access to this resource."
    
    elif "no such file or directory" in error_lower:
        return "The file or directory doesn't exist. Check the path and spelling, or use 'find' to locate it."
    
    elif "command not found" in error_lower:
        return "This command isn't installed or isn't in your PATH. Try installing the required package."
    
    elif "connection refused" in error_lower:
        return "The service isn't running or is blocking connections. Check if the service is active."
    
    return None

def test_api_connection() -> bool:
    """Test if we can connect to Gemini AI API"""
    if not GEMINI_API_KEY:
        return False
    
    try:
        response = make_ai_request("Hello")
        return "error" not in response.lower()
    except:
        return False

# Alias for backward compatibility
create_todo_list = create_agent_todos
