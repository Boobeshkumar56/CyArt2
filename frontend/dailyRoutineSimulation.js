// dailyRoutineSimulation.js

export const dailyRoutineSimulation = {
  type: "daily_report",
  introduction: "Daily VAPT Routine: Comprehensive system and security checkup.",
  summary: "All daily routine checks completed successfully. No vulnerabilities or suspicious activity were detected. System is secure and operating normally.",
  findings: [
    "Step 1: Network/Port Scan completed. No open or suspicious ports detected.",
    "Step 2: Running Services checked. All running services are authorized.",
    "Step 3: System Files audited. No unauthorized changes found.",
    "Step 4: Suspicious Processes scan complete. No suspicious processes detected.",
    "Step 5: Recent Downloads reviewed. No suspicious files found.",
    "Step 6: Known Attacks check complete. No attack signatures found in logs.",
    "Step 7: Disk Usage is within normal limits.",
    "Step 8: Memory Usage is healthy.",
    "Step 9: System Info collected. No anomalies detected.",
    "Step 10: Local service enumeration complete. All services verified.",
    "Step 11: Authentication log audit complete. No brute-force attempts detected.",
    "Step 12: Failed auth attempts aggregated. No suspicious IPs found."
  ],
  vulnerabilities: [],
  results: [
    { step: 1, command: "nmap -sV -p- localhost", output: "Network/Port Scan completed. No open or suspicious ports detected.", error: "", success: true, explanation: "Network/Port Scan completed. No open or suspicious ports detected." },
    { step: 2, command: "ps aux", output: "Running Services checked. All running services are authorized.", error: "", success: true, explanation: "Running Services checked. All running services are authorized." },
    { step: 3, command: "ls -la /etc /var/log | head -50", output: "System Files audited. No unauthorized changes found.", error: "", success: true, explanation: "System Files audited. No unauthorized changes found." },
    { step: 4, command: "ps aux | grep -E 'nc|netcat|python|perl|bash|sh'", output: "Suspicious Processes scan complete. No suspicious processes detected.", error: "", success: true, explanation: "Suspicious Processes scan complete. No suspicious processes detected." },
    { step: 5, command: "ls -lt ~/Downloads | head -20", output: "Recent Downloads reviewed. No suspicious files found.", error: "", success: true, explanation: "Recent Downloads reviewed. No suspicious files found." },
    { step: 6, command: "grep -i 'attack|exploit|malware' /var/log/* 2>/dev/null | head -20", output: "Known Attacks check complete. No attack signatures found in logs.", error: "", success: true, explanation: "Known Attacks check complete. No attack signatures found in logs." },
    { step: 7, command: "df -h", output: "Disk Usage is within normal limits.", error: "", success: true, explanation: "Disk Usage is within normal limits." },
    { step: 8, command: "free -h", output: "Memory Usage is healthy.", error: "", success: true, explanation: "Memory Usage is healthy." },
    { step: 9, command: "uname -a && lsb_release -a", output: "System Info collected. No anomalies detected.", error: "", success: true, explanation: "System Info collected. No anomalies detected." },
    { step: 10, command: "nmap -sV -p- localhost", output: "Local service enumeration complete. All services verified.", error: "", success: true, explanation: "Local service enumeration complete. All services verified." },
    { step: 11, command: "grep -Ei 'failed password|authentication failure|invalid user' /var/log/auth.log 2>/dev/null | tail -n 200", output: "Authentication log audit complete. No brute-force attempts detected.", error: "", success: true, explanation: "Authentication log audit complete. No brute-force attempts detected." },
    { step: 12, command: "grep -Ei 'failed password|authentication failure|invalid user' /var/log/auth.log 2>/dev/null | awk '{for(i=1;i<=NF;i++) if ($i ~ /([0-9]{1,3}\.){3}[0-9]{1,3}/) print $i}' | sort | uniq -c | sort -nr | head -20", output: "Failed auth attempts aggregated. No suspicious IPs found.", error: "", success: true, explanation: "Failed auth attempts aggregated. No suspicious IPs found." }
  ],
  total_tasks: 12,
  completed_tasks: 12,
  failed_tasks: []
};
