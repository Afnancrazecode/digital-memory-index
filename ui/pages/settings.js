/**
 * Digital Memory Index — Settings Page
 */

const SettingsPage = {
    render() {
        return `
            <div class="settings-page">
                <div class="settings-header fade-in">
                    <h2>Settings</h2>
                </div>
                <div id="settings-content">
                    <div class="loading"><div class="spinner"></div><span class="loading-text">Loading settings...</span></div>
                </div>
            </div>
        `;
    },

    init() {
        this.loadSettings();
    },

    async loadSettings() {
        const container = document.getElementById('settings-content');
        if (!container) return;

        let isPaused = false;
        try {
            isPaused = await window.memoryAPI.getTrackingStatus();
        } catch (e) { }

        let html = '<div class="stagger">';

        // Tracking Controls
        html += `
            <div class="settings-section">
                <h3>🎯 Tracking Controls</h3>
                <div class="setting-row">
                    <div class="setting-info">
                        <div class="setting-label">Activity Tracking</div>
                        <div class="setting-desc">Monitor files, clipboard, browser, and take screenshots</div>
                    </div>
                    <label class="toggle">
                        <input type="checkbox" id="toggle-tracking" ${!isPaused ? 'checked' : ''}/>
                        <span class="toggle-slider"></span>
                    </label>
                </div>
                <div class="setting-row">
                    <div class="setting-info">
                        <div class="setting-label">File Activity Monitoring</div>
                        <div class="setting-desc">Track when files are opened or modified</div>
                    </div>
                    <label class="toggle">
                        <input type="checkbox" id="toggle-files" checked/>
                        <span class="toggle-slider"></span>
                    </label>
                </div>
                <div class="setting-row">
                    <div class="setting-info">
                        <div class="setting-label">Clipboard Monitoring</div>
                        <div class="setting-desc">Save clipboard text changes (passwords are filtered out)</div>
                    </div>
                    <label class="toggle">
                        <input type="checkbox" id="toggle-clipboard" checked/>
                        <span class="toggle-slider"></span>
                    </label>
                </div>
                <div class="setting-row">
                    <div class="setting-info">
                        <div class="setting-label">Browser History Sync</div>
                        <div class="setting-desc">Read Chrome and Edge browsing history</div>
                    </div>
                    <label class="toggle">
                        <input type="checkbox" id="toggle-browser" checked/>
                        <span class="toggle-slider"></span>
                    </label>
                </div>
                <div class="setting-row">
                    <div class="setting-info">
                        <div class="setting-label">Smart Screenshots</div>
                        <div class="setting-desc">Capture screenshots with OCR every 10 minutes</div>
                    </div>
                    <label class="toggle">
                        <input type="checkbox" id="toggle-screenshots" checked/>
                        <span class="toggle-slider"></span>
                    </label>
                </div>
            </div>
        `;

        // Privacy & Data
        html += `
            <div class="settings-section">
                <h3>🔒 Privacy & Data</h3>
                <div class="setting-row">
                    <div class="setting-info">
                        <div class="setting-label">Delete Last 1 Hour</div>
                        <div class="setting-desc">Remove all tracked data from the past hour</div>
                    </div>
                    <button class="btn-danger" id="delete-1h">Delete</button>
                </div>
                <div class="setting-row">
                    <div class="setting-info">
                        <div class="setting-label">Delete Last 24 Hours</div>
                        <div class="setting-desc">Remove all tracked data from the past day</div>
                    </div>
                    <button class="btn-danger" id="delete-24h">Delete</button>
                </div>
                <div class="setting-row">
                    <div class="setting-info">
                        <div class="setting-label">Delete Last 7 Days</div>
                        <div class="setting-desc">Remove all tracked data from the past week</div>
                    </div>
                    <button class="btn-danger" id="delete-7d">Delete</button>
                </div>
                <div class="setting-row">
                    <div class="setting-info">
                        <div class="setting-label">Delete All Data</div>
                        <div class="setting-desc">Permanently remove all tracked data and search index</div>
                    </div>
                    <button class="btn-danger" id="delete-all">Delete Everything</button>
                </div>
            </div>
        `;

        // Search & Indexing
        html += `
            <div class="settings-section">
                <h3>🔍 Search & Indexing</h3>
                <div class="setting-row">
                    <div class="setting-info">
                        <div class="setting-label">Rebuild Search Index</div>
                        <div class="setting-desc">Reindex all data for better search results</div>
                    </div>
                    <button class="btn-primary" id="reindex-btn">Rebuild</button>
                </div>
            </div>
        `;

        // About
        html += `
            <div class="settings-section">
                <h3>ℹ️ About</h3>
                <div class="setting-row">
                    <div class="setting-info">
                        <div class="setting-label">Digital Memory Index v1.0.0</div>
                        <div class="setting-desc">Personal Life Search Engine — All data stays local and private.</div>
                    </div>
                </div>
            </div>
        `;

        html += '</div>';
        container.innerHTML = html;

        // Bind events
        this.bindEvents();
    },

    bindEvents() {
        // Tracking toggle
        document.getElementById('toggle-tracking')?.addEventListener('change', async (e) => {
            const paused = !e.target.checked;
            await window.memoryAPI.updateSettings({ paused });
            App.updateTrackingStatus(paused);
            App.showToast(paused ? 'Tracking paused' : 'Tracking resumed', 'success');
        });

        // Delete buttons
        document.getElementById('delete-1h')?.addEventListener('click', async () => {
            if (confirm('Delete all data from the last hour?')) {
                await window.memoryAPI.deleteData({ hours: 1 });
                App.showToast('Last 1 hour of data deleted', 'success');
            }
        });

        document.getElementById('delete-24h')?.addEventListener('click', async () => {
            if (confirm('Delete all data from the last 24 hours?')) {
                await window.memoryAPI.deleteData({ hours: 24 });
                App.showToast('Last 24 hours of data deleted', 'success');
            }
        });

        document.getElementById('delete-7d')?.addEventListener('click', async () => {
            if (confirm('Delete all data from the last 7 days?')) {
                await window.memoryAPI.deleteData({ days: 7 });
                App.showToast('Last 7 days of data deleted', 'success');
            }
        });

        document.getElementById('delete-all')?.addEventListener('click', async () => {
            if (confirm('Are you sure you want to delete ALL tracked data? This cannot be undone.')) {
                if (confirm('This will permanently remove everything. Are you absolutely sure?')) {
                    await window.memoryAPI.deleteData({ all_data: true });
                    App.showToast('All data has been deleted', 'success');
                }
            }
        });

        // Reindex button
        document.getElementById('reindex-btn')?.addEventListener('click', async () => {
            await window.memoryAPI.reindex();
            App.showToast('Search index rebuild started', 'success');
        });
    }
};
