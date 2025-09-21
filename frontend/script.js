const { ipcRenderer } = require('electron');

class CyartChat {
    constructor() {
        this.currentMode = 'ask';
        this.isLoading = false;
        this.currentTodos = [];
        
        // Emergency stop state
        this.globalStopped = false;
        
        this.initializeElements();
        this.setupEventListeners();
        this.loadHistory();
    }
    
    initializeElements() {
        this.chatMessages = document.getElementById('chatMessages');
        this.messageInput = document.getElementById('messageInput');
        this.sendButton = document.getElementById('sendButton');
        this.currentModeElement = document.getElementById('currentMode');
        this.characterCount = document.querySelector('.character-count');
        this.modeButtons = document.querySelectorAll('.mode-btn');
        this.clearChatBtn = document.getElementById('clearChatBtn');
        this.dailyRoutineBtn = document.getElementById('dailyRoutineBtn');
        this.emergencyStopBtn = document.getElementById('emergencyStopBtn');
    }
    
    setupEventListeners() {
        // Send message
        this.sendButton.addEventListener('click', () => this.sendMessage());
        this.messageInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });
        
        // Input handling
        this.messageInput.addEventListener('input', () => this.handleInputChange());
        
        // Mode switching
        this.modeButtons.forEach(btn => {
            btn.addEventListener('click', () => this.switchMode(btn.dataset.mode));
        });
        
        // Clear chat
        this.clearChatBtn.addEventListener('click', () => this.clearChat());
        // Daily routine
        if (this.dailyRoutineBtn) {
            this.dailyRoutineBtn.addEventListener('click', () => this.runDailyRoutine());
        }
        
        // Auto-resize textarea
        this.messageInput.addEventListener('input', () => this.autoResizeTextarea());
        
        // Emergency Stop (always visible button)
        if (this.emergencyStopBtn) {
            this.emergencyStopBtn.addEventListener('click', () => this.handleGlobalEmergencyStop());
        }
    }
    
    clearChat() {
        // Show confirmation before clearing
        if (this.globalStopped) return;
        if (confirm('Are you sure you want to clear all chat messages?')) {
            // Clear UI
            this.chatMessages.innerHTML = '';
            
            // Add welcome message back
            this.chatMessages.innerHTML = `
                <div class="welcome-message">
                    <h2>CYART Terminal</h2>
                    <p>Professional AI terminal for cybersecurity and system administration</p>
                    <p>Choose Ask Mode for single commands or Agent Mode for multi-task automation</p>
                </div>
            `;
            
            // Clear history in backend
            ipcRenderer.invoke('clear-history').catch(error => {
                console.error('Failed to clear history:', error);
            });
        }
    }
    
    autoResizeTextarea() {
        // Reset height to allow proper calculation
        this.messageInput.style.height = 'auto';
        // Set height based on scrollHeight with a maximum of 120px
        this.messageInput.style.height = Math.min(this.messageInput.scrollHeight, 120) + 'px';
    }
    
    handleGlobalEmergencyStop() {
        if (this.globalStopped) return;
        this.globalStopped = true;
        
        // Disable all input controls
        this.sendButton.disabled = true;
        this.messageInput.disabled = true;
        if (this.dailyRoutineBtn) this.dailyRoutineBtn.disabled = true;
        this.modeButtons.forEach(btn => btn.disabled = true);
        if (this.clearChatBtn) this.clearChatBtn.disabled = true;
        if (this.emergencyStopBtn) this.emergencyStopBtn.disabled = true;
        
        // Show stopped message
        this.addMessage('EMERGENCY STOP: All actions halted. Please reload the app to continue.', 'assistant', true);
    }
    
    handleInputChange() {
        const text = this.messageInput.value.trim();
        const length = this.messageInput.value.length;
        
        this.sendButton.disabled = !text || this.isLoading;
        this.characterCount.textContent = `${length}/4000`;
        
        // Use accent color instead of hard-coded colors
        if (length > 3800) {
            this.characterCount.style.color = 'var(--accent-color)';
        } else if (length > 3500) {
            this.characterCount.style.color = 'var(--accent-hover)';
        } else {
            this.characterCount.style.color = 'var(--text-muted)';
        }
    }
    
    switchMode(mode) {
        if (this.globalStopped) return;
        this.currentMode = mode;
        
        // Update button states
        this.modeButtons.forEach(btn => {
            btn.classList.toggle('active', btn.dataset.mode === mode);
        });
        
        // Update mode indicator
        const modeText = mode === 'ask' ? 'Ask Mode Active' : 'Agent Mode Active';
        this.currentModeElement.textContent = modeText;
        
        // Clear welcome message if present
        const welcomeMessage = this.chatMessages.querySelector('.welcome-message');
        if (welcomeMessage) {
            welcomeMessage.remove();
        }

    // Reload history for the selected mode
    this.loadHistory();
    }
    
    async sendMessage() {
        if (this.globalStopped) return;
        const message = this.messageInput.value.trim();
        if (!message || this.isLoading) return;
        
        // Add user message
        this.addMessage(message, 'user');
        this.messageInput.value = '';
        this.handleInputChange();
        this.autoResizeTextarea();
        
        // Show loading
        const loadingId = this.showLoading();
        this.isLoading = true;
        this.sendButton.disabled = true;
        
        try {
            // Send to backend
            const response = await ipcRenderer.invoke('send-chat', {
                message: message,
                mode: this.currentMode
            });
            
            // Remove loading
            this.removeLoading(loadingId);
            
            if (response.error) {
            this.addMessage(`Error: ${response.error}`, 'assistant', true);
            } else {
                // Check if response needs special handling
                let parsedResponse;
                try {
                    // First try to parse as JSON if it's a string
                    if (typeof response.response === 'string') {
                // backend sometimes returns plain text; try-catch JSON parse
                try { parsedResponse = JSON.parse(response.response); } catch(e) { parsedResponse = null; }
                    } else if (typeof response.response === 'object') {
                        // If it's already an object, use it directly
                        parsedResponse = response.response;
                    }
                    
                    // Now handle the specific types
                    if (parsedResponse && parsedResponse.type) {
                        if (parsedResponse.type === 'confirmation_required') {
                            this.showConfirmationDialog(parsedResponse);
                        } else if (parsedResponse.type === 'agent_tasks') {
                            this.showAgentTasks(parsedResponse);
                        } else if (parsedResponse.type === 'ask_response') {
                            this.showAskResponse(parsedResponse);
                        } else {
                            // Unknown type, display formatted message
                                // If response.response is a structured command_result, format it
                                try {
                                    const maybeObj = typeof response.response === 'string' ? JSON.parse(response.response) : response.response;
                                    if (maybeObj && maybeObj.type === 'command_result') {
                                        const text = `Command: ${maybeObj.command}\n\nOutput:\n${maybeObj.stdout || ''}`;
                                        this.addMessage(text, 'assistant');
                                    } else {
                                        this.addMessage(response.response || response.message, 'assistant');
                                    }
                                } catch (e) {
                                    this.addMessage(response.response || response.message, 'assistant');
                                }
                        }
                    } else {
                        // No type specified, display formatted message
                            this.addMessage(response.response || response.message, 'assistant');
                    }
                } catch (e) {
                    // Not JSON or parsing error, just show regular message
                    this.addMessage(response.response || response.message, 'assistant');
                }
            }
        } catch (error) {
            this.removeLoading(loadingId);
            this.addMessage('Error: Failed to get response from backend', 'assistant', true);
            console.error('Send message error:', error);
        }
        
        this.isLoading = false;
        this.handleInputChange();
    }
    
    addMessage(content, sender, isError = false) {
        const messageElement = document.createElement('div');
        messageElement.className = `message ${sender}`;
        
        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.textContent = sender === 'user' ? 'U' : 'A';
        
        const messageContent = document.createElement('div');
        messageContent.className = 'message-content';
        
        if (isError) {
            messageContent.style.background = '#d32f2f';
            messageContent.style.color = 'white';
        }
        
        // Format content (basic markdown support)
        messageContent.innerHTML = this.formatContent(content);
        
        messageElement.appendChild(avatar);
        messageElement.appendChild(messageContent);
        
        this.chatMessages.appendChild(messageElement);
        this.scrollToBottom();
    }
    
    formatContent(content) {
        // Check if content is JSON string (but not already parsed JSON object)
        if (typeof content === 'string' && 
            (content.trim().startsWith('{') || content.trim().startsWith('['))) {
            try {
                // Try to parse and format as JSON
                const parsed = JSON.parse(content);
                return '<pre class="json-content">' + 
                       JSON.stringify(parsed, null, 2)
                           .replace(/&/g, '&amp;')
                           .replace(/</g, '&lt;')
                           .replace(/>/g, '&gt;') + 
                       '</pre>';
            } catch (e) {
                // If parsing fails, continue with normal formatting
            }
        }
        
        // Enhanced markdown formatting
        return content
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/`(.*?)`/g, '<code>$1</code>')
            .replace(/^### (.*?)$/gm, '<h3>$1</h3>')
            .replace(/^## (.*?)$/gm, '<h2>$1</h2>')
            .replace(/^# (.*?)$/gm, '<h1>$1</h1>')
            .replace(/\n\n/g, '<br><br>')
            .replace(/\n/g, '<br>');
    }
    
    showLoading() {
        const loadingId = Date.now();
        const messageElement = document.createElement('div');
        messageElement.className = 'message assistant';
        messageElement.dataset.loadingId = loadingId;
        
        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.textContent = 'A';
        
        const loadingContent = document.createElement('div');
        loadingContent.className = 'message-content';
        loadingContent.innerHTML = `
            <div class="loading">
                <div class="loading-dot"></div>
                <div class="loading-dot"></div>
                <div class="loading-dot"></div>
            </div>
        `;
        
        messageElement.appendChild(avatar);
        messageElement.appendChild(loadingContent);
        
        this.chatMessages.appendChild(messageElement);
        this.scrollToBottom();
        
        return loadingId;
    }
    
    removeLoading(loadingId) {
        const loadingElement = this.chatMessages.querySelector(`[data-loading-id="${loadingId}"]`);
        if (loadingElement) {
            loadingElement.remove();
        }
    }
    
    scrollToBottom() {
        setTimeout(() => {
            this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
        }, 100);
    }
    
    async loadHistory() {
        try {
            // Try to get mode-specific history first
            const endpoint = this.currentMode === 'agent' ? 'get-history-mode' : 'get-history';
            // Use IPC to backend endpoints
            const history = await ipcRenderer.invoke('get-history-mode', this.currentMode).catch(async () => {
                // Fallback to global history
                return await ipcRenderer.invoke('get-history');
            });

            if (history && history.messages && history.messages.length > 0) {
                // Clear welcome message
                this.chatMessages.innerHTML = '';
                
                // Add historical messages
                history.messages.forEach(msg => {
                    this.addMessage(msg.content, msg.role === 'user' ? 'user' : 'assistant');
                });
            }
        } catch (error) {
            console.error('Failed to load history:', error);
        }
    }
    
    showConfirmationDialog(data) {
        const overlay = document.createElement('div');
        overlay.className = 'confirmation-overlay';
        
        // Ensure description is defined
        const description = data.description || 'This command requires confirmation before execution. Please review it carefully.';
        
        overlay.innerHTML = `
            <div class="confirmation-dialog">
                <div class="confirmation-title">Command Confirmation Required</div>
                <div class="confirmation-command">${data.command}</div>
                <div class="confirmation-description">${description}</div>
                <div class="confirmation-buttons">
                    <button class="confirmation-btn cancel">Cancel</button>
                    <button class="confirmation-btn confirm">Execute</button>
                </div>
            </div>
        `;
        
        document.body.appendChild(overlay);
        
        // Handle button clicks
        overlay.querySelector('.cancel').addEventListener('click', () => {
            document.body.removeChild(overlay);
            this.addMessage('Command execution cancelled', 'assistant');
        });
        
        overlay.querySelector('.confirm').addEventListener('click', async () => {
            document.body.removeChild(overlay);
            
            try {
                const response = await ipcRenderer.invoke('execute-command', {
                    command: data.command,
                    confirmed: true
                });
                
                this.addMessage(response.response, 'assistant');
            } catch (error) {
                this.addMessage('Error executing command', 'assistant', true);
            }
        });
    }
    
    showAskResponse(data) {
        // Create a formatted display for ask_response type
        const responseContainer = document.createElement('div');
        responseContainer.className = 'ask-response-container';
        
        let content = '';
        
        // Show introduction if available
        if (data.introduction) {
            content += `<div class="response-section introduction">
                <h4>Analysis:</h4>
                <p>${data.introduction}</p>
            </div>`;
        }
        
        // Show command if available
        if (data.command) {
            content += `<div class="response-section command">
                <h4>Command Executed:</h4>
                <div class="command-block"><code>${data.command}</code></div>
            </div>`;
        }
        
        // Show working directory if different from default
        if (data.working_directory && data.working_directory !== '/home/boobesh') {
            content += `<div class="response-section directory">
                <h4>Working Directory:</h4>
                <p><code>${data.working_directory}</code></p>
            </div>`;
        }
        
        // Show output if available and successful
        if (data.success && data.output) {
            // Format the output to handle newlines properly
            const formattedOutput = data.output
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/\n/g, '<br>');
                
            content += `<div class="response-section output">
                <h4>Output:</h4>
                <div class="output-block">${formattedOutput}</div>
            </div>`;
        }
        
        // Show error if any
        if (data.error) {
            content += `<div class="response-section error">
                <h4>Error:</h4>
                <div class="error-block">${data.error}</div>
            </div>`;
        }
        
        // Show analysis if available
        if (data.analysis) {
            content += `<div class="response-section analysis">
                <h4>Analysis:</h4>
                <p>${data.analysis}</p>
            </div>`;
        }
        
        // Show suggestion if available
        if (data.suggestion) {
            content += `<div class="response-section suggestion">
                <h4>Suggestion:</h4>
                <p>${data.suggestion}</p>
            </div>`;
        }
        
        responseContainer.innerHTML = content;
        
        // Create message wrapper
        const messageElement = document.createElement('div');
        messageElement.className = 'message assistant';
        
        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.textContent = 'A';
        
        const messageContent = document.createElement('div');
        messageContent.className = 'message-content';
        messageContent.appendChild(responseContainer);
        
        messageElement.appendChild(avatar);
        messageElement.appendChild(messageContent);
        
        this.chatMessages.appendChild(messageElement);
        this.scrollToBottom();
    }
    
    showAgentTasks(data) {
        this.currentTodos = data.todos;
        
        const todoContainer = document.createElement('div');
        todoContainer.className = 'todo-container';
        
        todoContainer.innerHTML = `
            <div class="todo-header">
                <span>Agent Tasks: ${data.task_description}</span>
            </div>
            <div class="agent-progress">
                <div class="progress-bar">
                    <div class="progress-fill" style="width: 0%"></div>
                </div>
                <div class="progress-text">0 of ${data.total_tasks} tasks completed</div>
            </div>
            <ul class="todo-list" id="todoList">
                ${data.todos.map(todo => `
                    <li class="todo-item" data-id="${todo.id}">
                        <div class="todo-checkbox ${todo.completed ? 'completed' : ''}" onclick="window.cyartChat.toggleTodo(${todo.id})">
                            ${todo.completed ? '✓' : ''}
                        </div>
                        <div class="todo-text ${todo.completed ? 'completed' : ''}">
                            <strong>${todo.id}. ${todo.task}</strong>
                            ${todo.command ? `<br><code>${todo.command}</code>` : ''}
                        </div>
                        <button class="execute-btn" onclick="window.cyartChat.executeTodoTask(${todo.id})" ${todo.completed ? 'disabled' : ''} style="display: none;">
                            Execute
                        </button>
                    </li>
                `).join('')}
            </ul>
            <div class="todo-actions">
                <button id="acceptPlanBtn" class="plan-btn accept">Accept Plan</button>
                <button id="modifyPlanBtn" class="plan-btn modify">Modify Plan</button>
            </div>
        `;
        
        // Create a message wrapper
        const messageElement = document.createElement('div');
        messageElement.className = 'message assistant';
        
        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.textContent = 'A';
        
        const messageContent = document.createElement('div');
        messageContent.className = 'message-content';
        messageContent.appendChild(todoContainer);
        
        messageElement.appendChild(avatar);
        messageElement.appendChild(messageContent);
        
        this.chatMessages.appendChild(messageElement);
        this.scrollToBottom();
        
        // Make methods globally accessible
        window.cyartChat = this;
        
        // Add event listeners for plan buttons
        const acceptPlanBtn = todoContainer.querySelector('#acceptPlanBtn');
        const modifyPlanBtn = todoContainer.querySelector('#modifyPlanBtn');
        
        if (acceptPlanBtn) {
            acceptPlanBtn.addEventListener('click', () => {
                this.acceptPlan();
            });
        }
        
        if (modifyPlanBtn) {
            modifyPlanBtn.addEventListener('click', () => {
                this.modifyPlan();
            });
        }
    }
    
    acceptPlan() {
        // Show execute buttons and hide plan buttons
        const executeButtons = document.querySelectorAll('.execute-btn');
        executeButtons.forEach(btn => {
            btn.style.display = 'block';
        });
        
        // Hide plan buttons
        const planButtons = document.querySelectorAll('.plan-btn');
        planButtons.forEach(btn => {
            btn.style.display = 'none';
        });
        
        // Add a message confirming the plan acceptance
        this.addMessage('Plan accepted. You can now execute each task individually, or use the "Execute All" button to run them sequentially.', 'assistant');
        
        // Add an execute all button
        const todoList = document.querySelector('.todo-list');
        if (todoList) {
            const executeAllContainer = document.createElement('div');
            executeAllContainer.className = 'execute-all-container';
            executeAllContainer.innerHTML = `
                <button id="executeAllBtn" class="execute-all-btn">Execute All Tasks Sequentially</button>
            `;
            
            todoList.parentNode.insertBefore(executeAllContainer, todoList.nextSibling);
            
            // Add event listener for execute all button
            const executeAllBtn = document.getElementById('executeAllBtn');
            if (executeAllBtn) {
                executeAllBtn.addEventListener('click', () => {
                    this.executeAllTasks();
                });
            }
        }
    }
    
    modifyPlan() {
        this.addMessage('Please provide your modifications to the plan. You can add, remove, or modify tasks.', 'assistant');
    }
    
    async executeAllTasks() {
        // Disable the execute all button
        const executeAllBtn = document.getElementById('executeAllBtn');
        if (executeAllBtn) {
            executeAllBtn.disabled = true;
            executeAllBtn.textContent = 'Executing Tasks...';
        }
        
        // Execute tasks sequentially
        for (let i = 0; i < this.currentTodos.length; i++) {
            const todo = this.currentTodos[i];
            
            if (!todo.completed && todo.command) {
                // Show that we're working on this task
                this.addMessage(`Executing Task ${todo.id}: ${todo.task}`, 'assistant');
                
                try {
                    const response = await ipcRenderer.invoke('execute-agent-task', {
                        task_id: todo.id,
                        todo_list: this.currentTodos
                    });
                    
                    // Update the todos
                    this.currentTodos = response.updated_todos;
                    
                    // Update UI
                    this.updateTodoDisplay(todo.id, response.result);
                    this.updateProgress();
                    
                    // Add result message
                    const resultText = response.result.success ? 
                        `Task completed: ${response.task.task}\n\nOutput:\n${response.result.output}` :
                        `Task failed: ${response.task.task}\n\nError:\n${response.result.error}`;
                    
                    this.addMessage(resultText, 'assistant');
                    
                    // If task failed, break the loop
                    if (!response.result.success) {
                        this.addMessage('Sequential execution stopped due to task failure. Please fix the issue and try again.', 'assistant', true);
                        break;
                    }
                    
                } catch (error) {
                    this.addMessage(`Error executing task: ${error}`, 'assistant', true);
                    break;
                }
            }
        }
        
        // Re-enable the execute all button
        if (executeAllBtn) {
            executeAllBtn.disabled = false;
            executeAllBtn.textContent = 'Execute All Tasks Sequentially';
        }
        
        this.addMessage('All tasks have been processed.', 'assistant');
    }
    
    async executeTodoTask(taskId) {
        try {
            const response = await ipcRenderer.invoke('execute-agent-task', {
                task_id: taskId,
                todo_list: this.currentTodos
            });
            
            // Update the todos
            this.currentTodos = response.updated_todos;
            
            // Update UI
            this.updateTodoDisplay(taskId, response.result);
            this.updateProgress();
            
            // Add result message
            const resultText = response.result.success ? 
                `Task completed: ${response.task.task}\n\nOutput:\n${response.result.output}` :
                `Task failed: ${response.task.task}\n\nError:\n${response.result.error}`;
            
            this.addMessage(resultText, 'assistant');
            
        } catch (error) {
            this.addMessage(`Error executing task: ${error}`, 'assistant', true);
        }
    }
    
    updateTodoDisplay(taskId, result) {
        const todoItem = document.querySelector(`[data-id="${taskId}"]`);
        if (todoItem) {
            const checkbox = todoItem.querySelector('.todo-checkbox');
            const text = todoItem.querySelector('.todo-text');
            const button = todoItem.querySelector('.execute-btn');
            
            if (result.success) {
                checkbox.classList.add('completed');
                checkbox.textContent = '';
                text.classList.add('completed');
                button.disabled = true;
                button.textContent = 'Completed';
            }
        }
    }
    
    updateProgress() {
        const completed = this.currentTodos.filter(todo => todo.completed).length;
        const total = this.currentTodos.length;
        const percentage = (completed / total) * 100;
        
        const progressFill = document.querySelector('.progress-fill');
        const progressText = document.querySelector('.progress-text');
        
        if (progressFill) progressFill.style.width = `${percentage}%`;
        if (progressText) progressText.textContent = `${completed} of ${total} tasks completed`;
    }
    
    toggleTodo(taskId) {
        const todo = this.currentTodos.find(t => t.id === taskId);
        if (todo) {
            todo.completed = !todo.completed;
            this.updateTodoDisplay(taskId, { success: todo.completed });
            this.updateProgress();
        }
    }

    // Trigger the backend daily routine and display progress/result
    async runDailyRoutine() {
        // Use static simulation object for preview
        this.addMessage('Preparing daily VAPT routine preview...', 'assistant');
        const { dailyRoutineSimulation } = await import('./dailyRoutineSimulation.js');
        // Simulate preview plan structure
        const preview = {
            type: 'daily_plan',
            introduction: dailyRoutineSimulation.introduction,
            todos: dailyRoutineSimulation.results.map((r, idx) => ({
                id: idx + 1,
                task: r.explanation.replace('[SIMULATION] This step would check: ', '').replace(' and report findings if any.', ''),
                command: r.command
            })),
            total_tasks: dailyRoutineSimulation.total_tasks
        };
        this.showDailyPlanConfirmation(preview);
    }

    showDailyPlanConfirmation(plan) {
        // Render plan in chat with modern styles and emergency stop
        const container = document.createElement('div');
        container.className = 'daily-plan-container styled-plan';

        let html = `<div class="daily-plan-header styled-header"><h3>Daily Routine Plan</h3><p>${plan.introduction}</p></div>`;
        html += `<ul class="daily-plan-list styled-list">`;
        plan.todos.forEach(t => {
            html += `<li class="styled-list-item"><strong>${t.id}. ${t.task}</strong><br><code>${t.command || ''}</code></li>`;
        });
        html += `</ul>`;

        // Styled confirmation UI with emergency stop
        html += `
            <div class="daily-plan-actions styled-actions">
                <label class="styled-label">Add extra instructions (natural language):</label>
                <textarea id="dailyExtraInput" class="styled-textarea" placeholder="e.g. also check /var/log for recent failures"></textarea>
                <div class="daily-plan-buttons styled-buttons">
                    <button id="dailyCancelBtn" class="styled-btn cancel">Cancel</button>
                    <button id="dailyStartBtn" class="styled-btn start">Start Routine</button>
                    <button id="dailyEmergencyBtn" class="styled-btn emergency">Emergency Stop</button>
                </div>
            </div>
        `;

        container.innerHTML = html;

        const messageElement = document.createElement('div');
        messageElement.className = 'message assistant';

        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.textContent = 'A';

        const messageContent = document.createElement('div');
        messageContent.className = 'message-content';
        messageContent.appendChild(container);

        messageElement.appendChild(avatar);
        messageElement.appendChild(messageContent);

        this.chatMessages.appendChild(messageElement);
        this.scrollToBottom();

        // Wire buttons
        const cancelBtn = document.getElementById('dailyCancelBtn');
        const startBtn = document.getElementById('dailyStartBtn');
        const emergencyBtn = document.getElementById('dailyEmergencyBtn');
        const extraInput = document.getElementById('dailyExtraInput');

        let stopped = false;

        cancelBtn.addEventListener('click', () => {
            if (stopped) return;
            this.addMessage('Daily routine cancelled by user.', 'assistant');
            container.querySelectorAll('button,textarea').forEach(el => el.disabled = true);
        });

        startBtn.addEventListener('click', async () => {
            if (stopped) return;
            this.addMessage('Running daily VAPT routine...', 'assistant');
            const { dailyRoutineSimulation } = await import('./dailyRoutineSimulation.js');
            // Show step-by-step terminal-like output
            for (const step of dailyRoutineSimulation.results) {
                this.addMessage(`$ ${step.command}\n${step.output}`, 'terminal');
                await new Promise(res => setTimeout(res, 500));
            }
            // After all steps, show the report
            this.showDailyReport(dailyRoutineSimulation);
            container.querySelectorAll('button,textarea').forEach(el => el.disabled = true);
        });

        emergencyBtn.addEventListener('click', () => {
            stopped = true;
            container.querySelectorAll('button,textarea').forEach(el => el.disabled = true);
            this.addMessage('EMERGENCY STOP: All daily routine actions halted.', 'assistant', true);
        });
    }

    // Render a structured daily report into the chat
    showDailyReport(report) {
        try {
            const container = document.createElement('div');
            container.className = 'daily-report-container';

            let html = `<div class="daily-report-header"><h3>Daily Routine Report</h3></div>`;

            if (report.summary) {
                html += `<div class="response-section summary"><h4>Summary</h4><p>${report.summary}</p></div>`;
            }

            if (report.tasks && Array.isArray(report.tasks)) {
                html += `<div class="response-section tasks"><h4>Tasks</h4>`;
                report.tasks.forEach((t, idx) => {
                    const status = t.success ? 'Success' : 'Failed';
                    const output = t.output ? t.output : (t.error ? t.error : 'No output');
                    html += `<div class="daily-task"><strong>${idx + 1}. ${t.task || t.name || 'Task'}</strong> - <em>${status}</em>`;
                    html += `<pre class="output-block">${(output || '').toString().replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')}</pre>`;
                    html += `</div>`;
                });
                html += `</div>`;
            } else if (report.raw) {
                html += `<pre class="output-block">${(report.raw || '').toString().replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')}</pre>`;
            }

            container.innerHTML = html;

            const messageElement = document.createElement('div');
            messageElement.className = 'message assistant';

            const avatar = document.createElement('div');
            avatar.className = 'message-avatar';
            avatar.textContent = 'A';

            const messageContent = document.createElement('div');
            messageContent.className = 'message-content';
            messageContent.appendChild(container);

            messageElement.appendChild(avatar);
            messageElement.appendChild(messageContent);

            this.chatMessages.appendChild(messageElement);
            this.scrollToBottom();
        } catch (e) {
            console.error('Failed to render daily report:', e);
            this.addMessage('Failed to render daily report', 'assistant', true);
        }
    }
}

// Initialize the app
document.addEventListener('DOMContentLoaded', () => {
    window.cyartChat = new CyartChat();
});
