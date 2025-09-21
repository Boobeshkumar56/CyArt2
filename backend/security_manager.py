"""
Security Manager - Command security analysis for CYART
"""
import re
from enum import Enum
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

class RiskLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

@dataclass
class SecurityAnalysis:
    command: str
    risk_level: RiskLevel
    requires_approval: bool
    warnings: List[str]
    explanation: str
    category: str

class SecurityManager:
    def __init__(self):
        # Dangerous command patterns
        self.dangerous_patterns = [
            (r'\brm\s+-rf\s*/', RiskLevel.CRITICAL, "Recursive deletion of root or system directories"),
            (r'\brm\s+-rf\s+\*', RiskLevel.CRITICAL, "Recursive deletion with wildcards"),
            (r'\bdd\s+if=.*of=', RiskLevel.CRITICAL, "Direct disk write operations"),
            (r'\bmkfs\b', RiskLevel.CRITICAL, "File system formatting"),
            (r'\bfdisk\b', RiskLevel.CRITICAL, "Disk partitioning"),
            (r'\bparted\b', RiskLevel.CRITICAL, "Disk partitioning"),
            (r'\bformat\b', RiskLevel.CRITICAL, "Disk formatting"),
            (r'\bshred\b', RiskLevel.HIGH, "Secure file deletion"),
            (r'\bwipe\b', RiskLevel.HIGH, "Secure file deletion"),
            (r'\brm\s+.*-rf', RiskLevel.HIGH, "Recursive file deletion"),
            (r'\bsudo\s+rm', RiskLevel.HIGH, "Privileged file deletion"),
            (r'\bchmod\s+777', RiskLevel.MEDIUM, "Overly permissive permissions"),
            (r'\bchmod\s+-R\s+777', RiskLevel.HIGH, "Recursive permissive permissions"),
            (r'\bchown\s+.*:\s*/.*', RiskLevel.MEDIUM, "System file ownership changes"),
            (r'>\s*/dev/sd[a-z]', RiskLevel.CRITICAL, "Direct disk device write"),
            (r'\bfind\s+/.*-delete', RiskLevel.HIGH, "Find and delete operations"),
            (r'\btruncate\s+-s\s*0', RiskLevel.MEDIUM, "File truncation"),
            (r'/etc/passwd', RiskLevel.HIGH, "System user file access"),
            (r'/etc/shadow', RiskLevel.CRITICAL, "System password file access"),
            (r'\bsu\s+-', RiskLevel.HIGH, "User switching"),
            (r'\bsudo\s+su', RiskLevel.HIGH, "Privilege escalation"),
        ]
        
        # Safe read-only commands
        self.safe_commands = [
            'ls', 'cat', 'head', 'tail', 'grep', 'find', 'locate', 'which', 'whereis',
            'ps', 'top', 'htop', 'uptime', 'free', 'df', 'du', 'mount', 'lsblk',
            'netstat', 'ss', 'ip', 'ifconfig', 'ping', 'traceroute', 'nslookup',
            'uname', 'whoami', 'id', 'groups', 'history', 'date', 'cal', 'pwd',
            'systemctl status', 'systemctl list', 'journalctl', 'dmesg'
        ]

    def analyze_command(self, command: str) -> Dict[str, Any]:
        """Analyze command for security risks"""
        if not command or not command.strip():
            return {
                "risk_level": RiskLevel.LOW,
                "requires_approval": False,
                "warnings": [],
                "explanation": "Empty command",
                "category": "empty"
            }

        command = command.strip()
        warnings = []
        risk_level = RiskLevel.LOW
        requires_approval = False
        category = "general"

        # Check against dangerous patterns
        for pattern, pattern_risk, warning in self.dangerous_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                warnings.append(warning)
                if pattern_risk.value > risk_level.value:
                    risk_level = pattern_risk
                requires_approval = True
                category = "dangerous"

        # Check if it's a safe read-only command
        cmd_parts = command.lower().split()
        if cmd_parts:
            main_cmd = cmd_parts[0]
            if any(safe_cmd.startswith(main_cmd) for safe_cmd in self.safe_commands):
                if risk_level == RiskLevel.LOW:
                    category = "safe"

        # Additional analysis
        if 'sudo' in command.lower():
            warnings.append("Command requires elevated privileges")
            if risk_level == RiskLevel.LOW:
                risk_level = RiskLevel.MEDIUM
            requires_approval = True

        if any(char in command for char in ['|', '&&', ';', '>']):
            warnings.append("Command contains shell operators")
            if risk_level == RiskLevel.LOW:
                risk_level = RiskLevel.MEDIUM

        # Auto-approve low risk commands
        if risk_level == RiskLevel.LOW and not warnings:
            requires_approval = False

        explanation = self._generate_explanation(command, category, risk_level)

        return {
            "risk_level": risk_level,
            "requires_approval": requires_approval,
            "warnings": warnings,
            "explanation": explanation,
            "category": category
        }

    def _generate_explanation(self, command: str, category: str, risk_level: RiskLevel) -> str:
        """Generate explanation for the command"""
        cmd_parts = command.lower().split()
        if not cmd_parts:
            return "No command specified"

        main_cmd = cmd_parts[0]

        explanations = {
            # File operations
            'ls': "Lists directory contents - safe read operation",
            'cat': "Displays file contents - safe read operation", 
            'head': "Shows first lines of file - safe read operation",
            'tail': "Shows last lines of file - safe read operation",
            'find': "Searches for files and directories",
            'grep': "Searches text patterns in files",
            'chmod': "Changes file permissions - can affect security",
            'chown': "Changes file ownership - can affect security",
            'rm': "Deletes files or directories - potentially destructive",
            'mv': "Moves or renames files",
            'cp': "Copies files or directories",
            
            # System information
            'ps': "Shows running processes - safe monitoring",
            'top': "Shows real-time process information - safe monitoring",
            'htop': "Interactive process viewer - safe monitoring",
            'uptime': "Shows system uptime and load - safe information",
            'free': "Shows memory usage - safe information",
            'df': "Shows disk space usage - safe information",
            'du': "Shows directory space usage - safe information",
            'uname': "Shows system information - safe information",
            'whoami': "Shows current username - safe information",
            'id': "Shows user and group IDs - safe information",
            
            # Network operations
            'netstat': "Shows network connections - safe monitoring",
            'ss': "Shows socket statistics - safe monitoring",
            'ip': "Shows/configures network interface",
            'ping': "Tests network connectivity - safe testing",
            'curl': "Transfers data from/to servers",
            'wget': "Downloads files from web",
            
            # System control
            'systemctl': "Controls system services",
            'service': "Controls system services",
            'sudo': "Executes commands with elevated privileges - high risk",
            'su': "Switches user context - high risk",
        }

        base_explanation = explanations.get(main_cmd, f"Executes '{main_cmd}' command")
        
        if risk_level == RiskLevel.CRITICAL:
            return f"{base_explanation}. CRITICAL RISK: This command can cause irreversible system damage."
        elif risk_level == RiskLevel.HIGH:
            return f"{base_explanation}. HIGH RISK: This command can significantly impact system security or data."
        elif risk_level == RiskLevel.MEDIUM:
            return f"{base_explanation}. MEDIUM RISK: Review command carefully before execution."
        else:
            return f"{base_explanation}. LOW RISK: Generally safe to execute."

    def get_approval_prompt(self, analysis: Dict[str, Any]) -> str:
        """Generate approval prompt for risky commands"""
        risk_level = analysis['risk_level']
        warnings = analysis['warnings']
        explanation = analysis['explanation']
        
        prompt = f"🔐 SECURITY APPROVAL REQUIRED\n\n"
        prompt += f"Risk Level: {risk_level.value.upper()}\n\n"
        prompt += f"Analysis: {explanation}\n\n"
        
        if warnings:
            prompt += "⚠️ Security Warnings:\n"
            for warning in warnings:
                prompt += f"• {warning}\n"
            prompt += "\n"
        
        prompt += "Do you want to proceed with this command?"
        return prompt

    def check_system_requirements(self, command: str) -> List[str]:
        """Check if command requires specific system tools"""
        requirements = []
        cmd_parts = command.lower().split()
        
        if not cmd_parts:
            return requirements
        
        main_cmd = cmd_parts[0]
        
        # Common tools that might not be installed
        tool_requirements = {
            'nmap': 'nmap package',
            'netcat': 'netcat package',
            'nc': 'netcat package',
            'htop': 'htop package',
            'iftop': 'iftop package',
            'tcpdump': 'tcpdump package',
            'wireshark': 'wireshark package',
            'git': 'git package',
            'docker': 'docker package',
            'kubectl': 'kubectl package',
        }
        
        if main_cmd in tool_requirements:
            requirements.append(tool_requirements[main_cmd])
        
        return requirements

    def explain_command(self, command: str) -> str:
        """Provide detailed explanation of what a command does"""
        analysis = self.analyze_command(command)
        
        explanation = f"Command: {command}\n\n"
        explanation += f"Category: {analysis['category'].title()}\n"
        explanation += f"Risk Level: {analysis['risk_level'].value.upper()}\n\n"
        explanation += f"Description: {analysis['explanation']}\n\n"
        
        if analysis['warnings']:
            explanation += "Security Concerns:\n"
            for warning in analysis['warnings']:
                explanation += f"• {warning}\n"
            explanation += "\n"
        
        requirements = self.check_system_requirements(command)
        if requirements:
            explanation += "System Requirements:\n"
            for req in requirements:
                explanation += f"• {req}\n"
        
        return explanation
