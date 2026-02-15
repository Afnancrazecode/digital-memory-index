/**
 * Digital Memory Index — Electron Main Process
 * Manages window, system tray, and Python backend lifecycle.
 */

const { app, BrowserWindow, Tray, Menu, nativeImage, ipcMain, shell } = require('electron');
const path = require('path');
const { spawn } = require('child_process');
const http = require('http');

let mainWindow = null;
let tray = null;
let pythonProcess = null;
let isQuitting = false;
let trackingPaused = false;

const PYTHON_PORT = 5678;
const API_BASE = `http://127.0.0.1:${PYTHON_PORT}`;

// ---- Python Backend Management ----

function startPythonBackend() {
    const backendDir = path.join(__dirname, '..', 'backend');
    const mainPy = path.join(backendDir, 'main.py');

    // Try python then python3
    const pythonCmd = process.platform === 'win32' ? 'python' : 'python3';

    pythonProcess = spawn(pythonCmd, [mainPy], {
        cwd: backendDir,
        stdio: ['pipe', 'pipe', 'pipe'],
        env: { ...process.env, PYTHONUNBUFFERED: '1' },
    });

    pythonProcess.stdout.on('data', (data) => {
        console.log(`[Python] ${data.toString().trim()}`);
    });

    pythonProcess.stderr.on('data', (data) => {
        console.error(`[Python] ${data.toString().trim()}`);
    });

    pythonProcess.on('close', (code) => {
        console.log(`Python backend exited with code ${code}`);
        if (!isQuitting) {
            // Restart after 3 seconds if not intentionally quitting
            setTimeout(startPythonBackend, 3000);
        }
    });

    console.log('Python backend started');
}

function stopPythonBackend() {
    if (pythonProcess) {
        pythonProcess.kill();
        pythonProcess = null;
    }
}

function waitForBackend(retries = 30) {
    return new Promise((resolve, reject) => {
        const check = (attempt) => {
            const req = http.get(`${API_BASE}/api/status`, (res) => {
                resolve();
            });
            req.on('error', () => {
                if (attempt < retries) {
                    setTimeout(() => check(attempt + 1), 1000);
                } else {
                    resolve(); // Continue anyway, UI will show connection status
                }
            });
            req.setTimeout(2000, () => {
                req.destroy();
                if (attempt < retries) {
                    setTimeout(() => check(attempt + 1), 1000);
                } else {
                    resolve();
                }
            });
        };
        check(0);
    });
}

// ---- Window Management ----

function createWindow() {
    mainWindow = new BrowserWindow({
        width: 1200,
        height: 800,
        minWidth: 900,
        minHeight: 600,
        frame: false,
        titleBarStyle: 'hidden',
        backgroundColor: '#0a0e1a',
        webPreferences: {
            preload: path.join(__dirname, 'preload.js'),
            contextIsolation: true,
            nodeIntegration: false,
        },
        icon: path.join(__dirname, '..', 'assets', 'icon.png'),
        show: false,
    });

    mainWindow.loadFile(path.join(__dirname, '..', 'ui', 'index.html'));

    mainWindow.once('ready-to-show', () => {
        mainWindow.show();
    });

    mainWindow.on('close', (event) => {
        if (!isQuitting) {
            event.preventDefault();
            mainWindow.hide();
        }
    });
}

// ---- System Tray ----

function createTray() {
    // Create a simple tray icon (16x16 blue dot)
    const iconSize = 16;
    const canvas = nativeImage.createEmpty();

    tray = new Tray(nativeImage.createFromBuffer(
        Buffer.alloc(iconSize * iconSize * 4, 0),
        { width: iconSize, height: iconSize }
    ));

    updateTrayMenu();

    tray.setToolTip('Digital Memory Index');
    tray.on('double-click', () => {
        if (mainWindow) {
            mainWindow.show();
            mainWindow.focus();
        }
    });
}

function updateTrayMenu() {
    const contextMenu = Menu.buildFromTemplate([
        {
            label: 'Show Dashboard',
            click: () => {
                if (mainWindow) {
                    mainWindow.show();
                    mainWindow.focus();
                }
            },
        },
        { type: 'separator' },
        {
            label: trackingPaused ? '▶ Resume Tracking' : '⏸ Pause Tracking',
            click: async () => {
                trackingPaused = !trackingPaused;
                try {
                    const postData = JSON.stringify({ paused: trackingPaused });
                    const req = http.request(`${API_BASE}/api/settings`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json', 'Content-Length': postData.length },
                    });
                    req.write(postData);
                    req.end();
                } catch (e) {
                    console.error('Failed to update tracking:', e);
                }
                updateTrayMenu();
                if (mainWindow) {
                    mainWindow.webContents.send('tracking-status-changed', trackingPaused);
                }
            },
        },
        { type: 'separator' },
        {
            label: 'Quit',
            click: () => {
                isQuitting = true;
                stopPythonBackend();
                app.quit();
            },
        },
    ]);
    tray.setContextMenu(contextMenu);
}

// ---- IPC Handlers ----

function setupIPC() {
    ipcMain.handle('api-request', async (event, { method, endpoint, body }) => {
        return new Promise((resolve, reject) => {
            const url = `${API_BASE}${endpoint}`;
            const options = {
                method: method || 'GET',
                headers: { 'Content-Type': 'application/json' },
            };

            const req = http.request(url, options, (res) => {
                let data = '';
                res.on('data', (chunk) => { data += chunk; });
                res.on('end', () => {
                    try {
                        resolve(JSON.parse(data));
                    } catch (e) {
                        resolve({ error: 'Parse error', raw: data });
                    }
                });
            });

            req.on('error', (err) => {
                resolve({ error: err.message });
            });

            req.setTimeout(10000, () => {
                req.destroy();
                resolve({ error: 'Request timeout' });
            });

            if (body) {
                req.write(JSON.stringify(body));
            }
            req.end();
        });
    });

    ipcMain.handle('window-action', (event, action) => {
        if (!mainWindow) return;
        switch (action) {
            case 'minimize': mainWindow.minimize(); break;
            case 'maximize':
                if (mainWindow.isMaximized()) mainWindow.unmaximize();
                else mainWindow.maximize();
                break;
            case 'close': mainWindow.hide(); break;
        }
    });

    ipcMain.handle('get-tracking-status', () => trackingPaused);
}

// ---- App Lifecycle ----

app.whenReady().then(async () => {
    setupIPC();
    startPythonBackend();
    createWindow();
    createTray();

    // Wait for backend to be ready
    await waitForBackend();

    if (mainWindow) {
        mainWindow.webContents.send('backend-ready');
    }
});

app.on('window-all-closed', () => {
    // Don't quit on window close — stay in tray
});

app.on('before-quit', () => {
    isQuitting = true;
    stopPythonBackend();
});

app.on('activate', () => {
    if (mainWindow) {
        mainWindow.show();
    }
});
