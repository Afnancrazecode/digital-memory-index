/**
 * Digital Memory Index — Preload Script
 * Exposes secure API bridge to renderer process.
 */

const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('memoryAPI', {
    // API requests to Python backend
    search: (query) => ipcRenderer.invoke('api-request', { method: 'GET', endpoint: `/api/search?q=${encodeURIComponent(query)}` }),
    getTimeline: (date) => ipcRenderer.invoke('api-request', { method: 'GET', endpoint: date ? `/api/timeline?date=${date}` : '/api/timeline' }),
    getStats: () => ipcRenderer.invoke('api-request', { method: 'GET', endpoint: '/api/stats' }),
    getStatus: () => ipcRenderer.invoke('api-request', { method: 'GET', endpoint: '/api/status' }),
    updateSettings: (settings) => ipcRenderer.invoke('api-request', { method: 'POST', endpoint: '/api/settings', body: settings }),
    deleteData: (params) => ipcRenderer.invoke('api-request', { method: 'POST', endpoint: '/api/delete', body: params }),
    reindex: () => ipcRenderer.invoke('api-request', { method: 'POST', endpoint: '/api/reindex' }),

    // Window controls
    minimize: () => ipcRenderer.invoke('window-action', 'minimize'),
    maximize: () => ipcRenderer.invoke('window-action', 'maximize'),
    close: () => ipcRenderer.invoke('window-action', 'close'),

    // Tracking status
    getTrackingStatus: () => ipcRenderer.invoke('get-tracking-status'),

    // Event listeners
    onBackendReady: (callback) => ipcRenderer.on('backend-ready', callback),
    onTrackingStatusChanged: (callback) => ipcRenderer.on('tracking-status-changed', (_, paused) => callback(paused)),
});
