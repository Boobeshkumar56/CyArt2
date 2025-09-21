const { app, BrowserWindow, ipcMain } = require('electron');
const path = require('path');
const axios = require('axios');

class CyartApp {
  constructor() {
    this.mainWindow = null;
    this.isDevelopment = process.argv.includes('--development');
    
    this.initializeApp();
  }
  
  initializeApp() {
    // Reduce GL errors
    app.disableHardwareAcceleration();
    app.commandLine.appendSwitch('--disable-gpu-sandbox');
    
    app.whenReady().then(() => this.createMainWindow());
    app.on('window-all-closed', () => {
      if (process.platform !== 'darwin') app.quit();
    });
    app.on('activate', () => {
      if (BrowserWindow.getAllWindows().length === 0) this.createMainWindow();
    });
    
    this.setupIpcHandlers();
  }
  
  createMainWindow() {
    this.mainWindow = new BrowserWindow({
      width: 1200,
      height: 800,
      minWidth: 800,
      minHeight: 600,
      show: false,
      titleBarStyle: 'hidden',
      titleBarOverlay: {
        color: '#1a1a1a',
        symbolColor: '#74aa9c'
      },
      webPreferences: {
        nodeIntegration: true,
        contextIsolation: false,
        webSecurity: false
      }
    });
    
    this.mainWindow.loadFile('index.html');
    
    this.mainWindow.once('ready-to-show', () => {
      this.mainWindow.show();
    });
    
    if (this.isDevelopment) {
      this.mainWindow.webContents.openDevTools();
    }
  }
  
  setupIpcHandlers() {

    // Chat with mode selection
    ipcMain.handle('send-chat', async (event, { message, mode }) => {
      try {
        const response = await axios.post('http://localhost:8000/chat', {
          message: message,
          mode: mode,
          use_rag: false
        });
        return response.data;
      } catch (error) {
        console.error('Chat error:', error);
        return { error: 'Failed to get response' };
      }
    });

    // Handler for mode-specific history
    ipcMain.handle('get-history-mode', async (event, mode) => {
      try {
        const response = await axios.get(`http://localhost:8000/history/mode/${mode}`);
        return response.data;
      } catch (error) {
        console.error('History by mode error:', error);
        return { messages: [] };
      }
    });

    // Handler for daily routine (no-op, simulation handled in frontend)
    ipcMain.handle('daily-routine', async () => {
      return { error: 'Not implemented. Use frontend simulation.' };
    });
    
    // Execute confirmed command
    ipcMain.handle('execute-command', async (event, { command, confirmed }) => {
      try {
        const response = await axios.post('http://localhost:8000/execute-command', {
          command: command,
          confirmed: confirmed
        });
        
        // Ensure response is properly formed
        if (!response.data || !response.data.response) {
          return { 
            response: `Command executed, but no output was returned.
Command: ${command}`
          };
        }
        
        return response.data;
      } catch (error) {
        console.error('Execute command error:', error);
        return { 
          error: 'Failed to execute command',
          response: `Error executing command: ${error.message || 'Unknown error'}`
        };
      }
    });
    
    // Execute agent task
    ipcMain.handle('execute-agent-task', async (event, { task_id, todo_list }) => {
      try {
        const response = await axios.post('http://localhost:8000/execute-agent-task', {
          task_id: task_id,
          todo_list: todo_list
        });
        return response.data;
      } catch (error) {
        console.error('Agent task error:', error);
        return { error: 'Failed to execute task' };
      }
    });
    
    // Get chat history
    ipcMain.handle('get-history', async () => {
      try {
        const response = await axios.get('http://localhost:8000/history');
        return response.data;
      } catch (error) {
        console.error('History error:', error);
        return { messages: [] };
      }
    });
    
    // Clear chat history
    ipcMain.handle('clear-history', async () => {
      try {
        const response = await axios.delete('http://localhost:8000/history');
        return response.data;
      } catch (error) {
        console.error('Clear history error:', error);
        return { error: 'Failed to clear history' };
      }
    });
  }
}

new CyartApp();
