from typing import Dict
import subprocess
from config import get_timeout_for_command

def run_nmap(target: str = "localhost", options: str = "-sV -p-", extra: str = "") -> Dict:
    cmd = f"nmap {options} {target} {extra}".strip()
    timeout = get_timeout_for_command(cmd)
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return {
            "success": result.returncode == 0,
            "output": result.stdout,
            "error": result.stderr,
            "command": cmd,
            "return_code": result.returncode
        }
    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "output": "",
            "error": f"Nmap scan timed out after {timeout} seconds.",
            "command": cmd,
            "return_code": -1
        }
    except Exception as e:
        return {
            "success": False,
            "output": "",
            "error": str(e),
            "command": cmd,
            "return_code": -1
        }

def tool_info():
    return {
        "name": "nmap",
        "description": "Network/port scanner. Usage: run_nmap(target, options, extra)",
        "example": "run_nmap('localhost', '-sV -p-', '')"
    }
