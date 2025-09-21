const { app, BrowserWindow, ipcMain, shell, dialog } = require('electron');
const path = require('path');
const { spawn } = require('child_process');
const Store = require('electron-store');

class CyartApp {
  constructor() {
    this.mainWindow = null;
    this.pythonProcess = null;
    this.isDevelopment = process.argv.includes('--development');
    this.store = new Store();
    
    // App configuration - simpler window setup
    this.windowConfig = {
      width: 1400,
      height: 900,
      minWidth: 1000,
      minHeight: 700,
      show: false,
      frame: true, // Keep native frame for simplicity
      icon: path.join(__dirname, 'assets', 'icon.png'),
      webPreferences: {
        nodeIntegration: true,
        contextIsolation: false,
        webSecurity: false,
        enableRemoteModule: true
      }
    };
    
    this.initializeApp();
  }
  
  initializeApp() {
    // Disable GPU hardware acceleration to reduce GL errors
    app.disableHardwareAcceleration();
    
    // Add additional command line switches for better compatibility
    app.commandLine.appendSwitch('--disable-gpu-sandbox');
    app.commandLine.appendSwitch('--disable-software-rasterizer');
    app.commandLine.appendSwitch('--no-sandbox');
    
    // App event handlers
    app.whenReady().then(() => this.createMainWindow());
    app.on('window-all-closed', () => this.handleAppClose());
    app.on('activate', () => this.handleAppActivate());
    
    // IPC handlers
    this.setupIpcHandlers();
  }
  
  createMainWindow() {
    // Create the main application window
    this.mainWindow = new BrowserWindow(this.windowConfig);
    
    // Load the HTML file
    this.mainWindow.loadFile('src/index.html');
    
    // Window event handlers
    this.setupWindowEvents();
    
    // Start Python backend
    this.startPythonBackend();
    
    // Show window with fade-in animation
    this.showWindowWithAnimation();
    
    // Development tools
    if (this.isDevelopment) {
      this.mainWindow.webContents.openDevTools();
    }
  }
  
  setupWindowEvents() {
    // Window ready to show
    this.mainWindow.once('ready-to-show', () => {
      this.mainWindow.show();
    });
    
    // Window closed
    this.mainWindow.on('closed', () => {
      this.mainWindow = null;
      this.stopPythonBackend();
    });
    
    // Handle external links
    this.mainWindow.webContents.setWindowOpenHandler(({ url }) => {
      shell.openExternal(url);
      return { action: 'deny' };
    });
  }
  
  showWindowWithAnimation() {
    // Smooth fade-in animation
    this.mainWindow.setOpacity(0);
    this.mainWindow.show();
    
    let opacity = 0;
    const fadeIn = () => {
      opacity += 0.05;
      if (opacity <= 1) {
        this.mainWindow.setOpacity(opacity);
        setTimeout(fadeIn, 16); // 60fps animation
      } else {
        this.mainWindow.setOpacity(0.98); // Slight transparency for glass effect
      }
    };
    
    setTimeout(fadeIn, 100);
  }
  
  startPythonBackend() {
    try {
      // Use system Python3 instead of venv to avoid SSL issues
      const pythonPath = 'python3';
      const scriptPath = path.join(__dirname, 'backend_server.py');
      
      console.log(`Using Python: ${pythonPath}`);
      
      // Set environment variable for web mode
      const env = { ...process.env, CYART_WEB_MODE: 'true' };
      
      this.pythonProcess = spawn(pythonPath, [scriptPath], {
        stdio: ['pipe', 'pipe', 'pipe'],
        cwd: __dirname,
        env: env
      });
      
      this.pythonProcess.stdout.on('data', (data) => {
        console.log(`Python Backend: ${data}`);
        // Send data to renderer if needed
        if (this.mainWindow) {
          this.mainWindow.webContents.send('python-output', data.toString());
        }
      });
      
      this.pythonProcess.stderr.on('data', (data) => {
        console.error(`Python Backend Error: ${data}`);
        if (this.mainWindow) {
          this.mainWindow.webContents.send('python-error', data.toString());
        }
      });
      
      this.pythonProcess.on('close', (code) => {
        console.log(`Python backend process exited with code ${code}`);
      });
      
    } catch (error) {
      console.error('Failed to start Python backend:', error);
    }
  }
  
  stopPythonBackend() {
    if (this.pythonProcess) {
      this.pythonProcess.kill();
      this.pythonProcess = null;
    }
  }
  
  setupIpcHandlers() {
    // Window controls
    ipcMain.handle('window-minimize', () => {
      this.mainWindow?.minimize();
    });
    
    ipcMain.handle('window-maximize', () => {
      if (this.mainWindow?.isMaximized()) {
        this.mainWindow.unmaximize();
      } else {
        this.mainWindow?.maximize();
      }
    });
    
    ipcMain.handle('window-close', () => {
      this.mainWindow?.close();
    });
    
    // Python backend communication
    ipcMain.handle('python-execute', async (event, data) => {
      return new Promise((resolve, reject) => {
        try {
          if (!this.pythonProcess) {
            reject(new Error('Python backend not available'));
            return;
          }
          
          // Send data to Python backend
          this.pythonProcess.stdin.write(JSON.stringify(data) + '\\n');
          
          // Listen for response (simplified - in real implementation, use proper message handling)
          const timeout = setTimeout(() => {
            reject(new Error('Python backend timeout'));
          }, 30000);
          
          this.pythonProcess.stdout.once('data', (response) => {
            clearTimeout(timeout);
            try {
              const result = JSON.parse(response.toString());
              resolve(result);
            } catch (parseError) {
              resolve({ output: response.toString() });
            }
          });
          
        } catch (error) {
          reject(error);
        }
      });
    });
    
    // File operations
    ipcMain.handle('show-save-dialog', async () => {
      const result = await dialog.showSaveDialog(this.mainWindow, {
        filters: [
          { name: 'JSON Files', extensions: ['json'] },
          { name: 'Text Files', extensions: ['txt'] },
          { name: 'All Files', extensions: ['*'] }
        ]
      });
      return result;
    });
    
    ipcMain.handle('show-open-dialog', async () => {
      const result = await dialog.showOpenDialog(this.mainWindow, {
        properties: ['openFile'],
        filters: [
          { name: 'JSON Files', extensions: ['json'] },
          { name: 'Text Files', extensions: ['txt'] },
          { name: 'All Files', extensions: ['*'] }
        ]
      });
      return result;
    });
    
    // Settings
    ipcMain.handle('store-get', (event, key) => {
      return this.store.get(key);
    });
    
    ipcMain.handle('store-set', (event, key, value) => {
      this.store.set(key, value);
      return true;
    });
    
    // Theme management
    ipcMain.handle('get-theme', () => {
      return this.store.get('theme', 'dark');
    });
    
    ipcMain.handle('set-theme', (event, theme) => {
      this.store.set('theme', theme);
      return true;
    });
  }
  
  handleAppClose() {
    if (process.platform !== 'darwin') {
      app.quit();
    }
  }
  
  handleAppActivate() {
    if (BrowserWindow.getAllWindows().length === 0) {
      this.createMainWindow();
    }
  }
}

// Initialize the application
new CyartApp();

// Prevent navigation away from the app
app.on('web-contents-created', (event, contents) => {
  contents.on('will-navigate', (event, navigationUrl) => {
    const parsedUrl = new URL(navigationUrl);
    
    if (parsedUrl.origin !== 'file://') {
      event.preventDefault();
    }
  });
});

// Security: Prevent new window creation
app.on('web-contents-created', (event, contents) => {
  contents.setWindowOpenHandler(({ url }) => {
    shell.openExternal(url);
    return { action: 'deny' };
  });
});
