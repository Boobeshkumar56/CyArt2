# security_manager.py
import re
import subprocess
from typing import Dict, List, Tuple, Optional
from enum import Enum

class RiskLevel(Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class SecurityManager:
    def __init__(self):
        # Define risky command patterns with detailed explanations
        self.risk_patterns = {
            RiskLevel.CRITICAL: [
                (r'\brm\s+-rf\s+/', "Recursive force deletion from root - EXTREMELY DANGEROUS"),
                (r'\bdd\s+if=.*of=/dev/sd[a-z]', "Direct disk write - can destroy entire drive"),
                (r'\bmkfs\b', "Format filesystem - will erase all data"),
                (r'\bfdisk\b.*[/]dev', "Disk partitioning - can destroy partition table"),
                (r'\bparted\b.*[/]dev', "Partition management - can destroy data"),
                (r'\b:\(\)\{.*\}.*:', "Fork bomb - will crash system"),
                (r'>\s*/dev/sd[a-z]', "Direct write to disk device"),
                (r'\bwipefs\b', "Wipe filesystem signatures"),
            ],
            RiskLevel.HIGH: [
                (r'\brm\s+-rf\b', "Recursive force deletion"),
                (r'\brm\s+.*\*', "Wildcard deletion - can delete many files"),
                (r'\bchmod\s+000', "Remove all permissions - can break system"),
                (r'\bchmod\s+-R\s+777', "Grant full permissions recursively - security risk"),
                (r'\bchown\s+-R\s+.*:\s*/', "Change ownership recursively from root"),
                (r'\bsudo\s+rm', "Elevated deletion command"),
                (r'\bsu\s+-.*rm', "Switch user for deletion"),
                (r'\bfind\s+/.*-delete', "Find and delete files from root"),
                (r'\bshred\b', "Secure file deletion"),
                (r'\buserdel\b', "Delete user account"),
                (r'\bgroupdel\b', "Delete group"),
                (r'/etc/passwd', "Modify user accounts file"),
                (r'/etc/shadow', "Modify password file"),
                (r'\biptables\s+-F', "Flush firewall rules"),
                (r'\bufw\s+--force-reload', "Force reload firewall"),
            ],
            RiskLevel.MEDIUM: [
                (r'\bchmod\b', "Change file permissions"),
                (r'\bchown\b', "Change file ownership"),
                (r'\bsystemctl\s+(stop|disable)', "Stop or disable system service"),
                (r'\bservice\s+.*stop', "Stop system service"),
                (r'\bapt-get\s+remove', "Remove packages"),
                (r'\byum\s+remove', "Remove packages"),
                (r'\bpip\s+uninstall', "Uninstall Python package"),
                (r'\bmount\b', "Mount filesystem"),
                (r'\bumount\b', "Unmount filesystem"),
                (r'\bcrontab\s+-r', "Remove all cron jobs"),
                (r'\bkill\s+-9', "Force kill process"),
                (r'\bkillall\b', "Kill all processes by name"),
                (r'\bsudo\b', "Execute with elevated privileges"),
                (r'\bsu\s+', "Switch user"),
            ],
            RiskLevel.LOW: [
                (r'\bls\b', "List directory contents"),
                (r'\bpwd\b', "Print working directory"),
                (r'\bwhoami\b', "Show current user"),
                (r'\bdate\b', "Show date and time"),
                (r'\buptime\b', "Show system uptime"),
                (r'\bps\b', "Show running processes"),
                (r'\btop\b', "Show system processes"),
                (r'\bhtop\b', "Show system processes (enhanced)"),
                (r'\bdf\b', "Show disk usage"),
                (r'\bfree\b', "Show memory usage"),
                (r'\buname\b', "Show system information"),
            ]
        }
        
        # Commands that might need user input
        self.interactive_commands = [
            r'\bsudo\b',
            r'\bsu\s+',
            r'\bpasswd\b',
            r'\bapt-get\s+install',
            r'\byum\s+install',
            r'\bdnf\s+install',
            r'\bpip\s+install',
            r'\bnpm\s+install',
            r'\bgit\s+clone',
            r'\bwget\b',
            r'\bcurl\b.*-o',
        ]

    def analyze_command(self, command: str) -> Dict:
        """Analyze command and return risk assessment"""
        command_lower = command.lower().strip()
        
        analysis = {
            'command': command,
            'risk_level': RiskLevel.LOW,
            'risk_score': 0,
            'requires_approval': False,
            'is_interactive': False,
            'warnings': [],
            'explanations': [],
            'recommendations': []
        }
        
        # Check for risky patterns
        for risk_level, patterns in self.risk_patterns.items():
            for pattern, explanation in patterns:
                if re.search(pattern, command_lower, re.IGNORECASE):
                    if risk_level.value in ['HIGH', 'CRITICAL']:
                        analysis['risk_level'] = risk_level
                        analysis['requires_approval'] = True
                        analysis['warnings'].append(f"  {explanation}")
                    elif risk_level == RiskLevel.MEDIUM and analysis['risk_level'] == RiskLevel.LOW:
                        analysis['risk_level'] = risk_level
                        analysis['requires_approval'] = True
                        analysis['warnings'].append(f"  {explanation}")
                    
                    analysis['explanations'].append(explanation)
        
        # Check for interactive commands
        for pattern in self.interactive_commands:
            if re.search(pattern, command_lower, re.IGNORECASE):
                analysis['is_interactive'] = True
                analysis['warnings'].append("💬 Command may require user input")
                break
        
        # Set risk score
        risk_scores = {
            RiskLevel.LOW: 1,
            RiskLevel.MEDIUM: 3,
            RiskLevel.HIGH: 7,
            RiskLevel.CRITICAL: 10
        }
        analysis['risk_score'] = risk_scores[analysis['risk_level']]
        
        # Add recommendations
        if analysis['risk_level'] in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            analysis['recommendations'].extend([
                "🔍 Carefully review what this command will do",
                "💾 Ensure you have backups if this affects important data",
                "🧪 Consider testing in a safe environment first"
            ])
        
        if analysis['is_interactive']:
            analysis['recommendations'].append("🔑 You may need to provide passwords or confirmations")
        
        return analysis

    def is_safe_to_auto_execute(self, command: str) -> bool:
        """Check if command is safe to execute without approval"""
        analysis = self.analyze_command(command)
        return (analysis['risk_level'] == RiskLevel.LOW and 
                not analysis['is_interactive'] and 
                not analysis['requires_approval'])

    def get_approval_prompt(self, analysis: Dict) -> str:
        """Generate detailed approval prompt for risky commands"""
        command = analysis['command']
        risk_level = analysis['risk_level'].value
        
        prompt = f"""
🔐 SECURITY APPROVAL REQUIRED 🔐

Command: {command}
Risk Level: {risk_level}

"""
        
        if analysis['warnings']:
            prompt += "⚠️  WARNINGS:\n"
            for warning in analysis['warnings']:
                prompt += f"   • {warning}\n"
            prompt += "\n"
        
        if analysis['explanations']:
            prompt += "📋 WHAT THIS COMMAND DOES:\n"
            for explanation in analysis['explanations']:
                prompt += f"   • {explanation}\n"
            prompt += "\n"
        
        if analysis['recommendations']:
            prompt += " RECOMMENDATIONS:\n"
            for rec in analysis['recommendations']:
                prompt += f"   • {rec}\n"
            prompt += "\n"
        
        prompt += "Do you want to proceed with this command? (yes/no)"
        
        return prompt

    def explain_command(self, command: str) -> str:
        """Provide detailed explanation of what a command does"""
        cmd_parts = command.strip().split()
        if not cmd_parts:
            return "Empty command"
        
        main_cmd = cmd_parts[0]
        
        explanations = {
            'ls': "Lists files and directories in the current or specified directory",
            'cd': "Changes the current working directory",
            'pwd': "Prints the current working directory path",
            'mkdir': "Creates new directories",
            'rmdir': "Removes empty directories",
            'rm': "Removes (deletes) files and directories",
            'cp': "Copies files and directories",
            'mv': "Moves or renames files and directories",
            'find': "Searches for files and directories based on criteria",
            'grep': "Searches for text patterns within files",
            'cat': "Displays the contents of files",
            'less': "Views file contents page by page",
            'head': "Shows the first lines of a file",
            'tail': "Shows the last lines of a file",
            'chmod': "Changes file and directory permissions",
            'chown': "Changes file and directory ownership",
            'ps': "Shows currently running processes",
            'top': "Shows running processes with resource usage",
            'kill': "Terminates processes by process ID",
            'killall': "Terminates processes by name",
            'sudo': "Executes commands with elevated (root) privileges",
            'su': "Switches to another user account",
            'wget': "Downloads files from the internet",
            'curl': "Transfers data from/to servers",
            'ssh': "Connects to remote systems securely",
            'scp': "Securely copies files between systems",
            'systemctl': "Controls systemd services",
            'service': "Controls system services",
            'mount': "Mounts filesystems",
            'umount': "Unmounts filesystems",
            'df': "Shows disk space usage",
            'du': "Shows directory space usage",
            'free': "Shows memory usage",
            'uname': "Shows system information",
            'whoami': "Shows current username",
            'id': "Shows user and group IDs",
            'groups': "Shows user group memberships",
            'history': "Shows command history",
            'which': "Shows the path of commands",
            'whereis': "Locates binary, source, and manual files",
            'locate': "Finds files using a database",
            'tar': "Archives and compresses files",
            'gzip': "Compresses files",
            'gunzip': "Decompresses gzip files",
            'zip': "Creates zip archives",
            'unzip': "Extracts zip archives",
        }
        
        base_explanation = explanations.get(main_cmd, f"Command: {main_cmd}")
        
        # Add parameter analysis
        param_info = []
        if len(cmd_parts) > 1:
            for arg in cmd_parts[1:]:
                if arg.startswith('-'):
                    param_info.append(f"Option {arg}")
                elif arg.startswith('/'):
                    param_info.append(f"Path: {arg}")
                else:
                    param_info.append(f"Argument: {arg}")
        
        full_explanation = base_explanation
        if param_info:
            full_explanation += f"\nParameters: {', '.join(param_info)}"
        
        return full_explanation

    def check_system_requirements(self, command: str) -> List[str]:
        """Check if command has system requirements"""
        requirements = []
        
        # Check for package managers and suggest alternatives
        if re.search(r'\bapt-get\b', command):
            requirements.append("Requires APT package manager (Debian/Ubuntu)")
        elif re.search(r'\byum\b', command):
            requirements.append("Requires YUM package manager (Red Hat/CentOS)")
        elif re.search(r'\bdnf\b', command):
            requirements.append("Requires DNF package manager (Fedora)")
        
        # Check for specific tools
        tools_check = {
            r'\bnmap\b': "Requires nmap tool",
            r'\bwireshark\b': "Requires Wireshark",
            r'\bgit\b': "Requires Git",
            r'\bdocker\b': "Requires Docker",
            r'\bkubectl\b': "Requires Kubernetes CLI",
            r'\bpython3\b': "Requires Python 3",
            r'\bnode\b': "Requires Node.js",
            r'\bnpm\b': "Requires NPM",
        }
        
        for pattern, requirement in tools_check.items():
            if re.search(pattern, command, re.IGNORECASE):
                requirements.append(requirement)
        
        return requirements
