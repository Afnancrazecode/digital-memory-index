/**
 * Digital Memory Index — Statistics Page
 */

const StatsPage = {
    render() {
        return `
            <div class="stats-page">
                <div class="stats-header fade-in">
                    <h2>Statistics</h2>
                </div>
                <div id="stats-content">
                    <div class="loading"><div class="spinner"></div><span class="loading-text">Loading statistics...</span></div>
                </div>
            </div>
        `;
    },

    init() {
        this.loadStats();
    },

    async loadStats() {
        const container = document.getElementById('stats-content');
        if (!container) return;

        try {
            const data = await window.memoryAPI.getStats();

            if (data.error) {
                container.innerHTML = `<div class="empty-state"><div class="empty-state-icon">⚡</div><h3>Backend connecting...</h3><p>Please wait a moment.</p></div>`;
                return;
            }

            let html = '';

            // Overview cards
            html += `
                <div class="stats-overview stagger">
                    <div class="stat-card">
                        <div class="stat-card-icon">📄</div>
                        <div class="stat-card-value">${this.formatNumber(data.total_files || 0)}</div>
                        <div class="stat-card-label">Files Tracked</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-card-icon">📋</div>
                        <div class="stat-card-value">${this.formatNumber(data.total_clipboard || 0)}</div>
                        <div class="stat-card-label">Clipboard Entries</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-card-icon">🌐</div>
                        <div class="stat-card-value">${this.formatNumber(data.total_browser || 0)}</div>
                        <div class="stat-card-label">Pages Visited</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-card-icon">📸</div>
                        <div class="stat-card-value">${this.formatNumber(data.total_screenshots || 0)}</div>
                        <div class="stat-card-label">Screenshots</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-card-icon">🧠</div>
                        <div class="stat-card-value">${this.formatNumber(data.total_events || 0)}</div>
                        <div class="stat-card-label">Total Memories</div>
                    </div>
                </div>
            `;

            // Activity by hour chart
            const hourData = data.activity_by_hour || [];
            if (hourData.length > 0) {
                const maxCount = Math.max(...hourData.map(h => h.count), 1);
                html += `
                    <div class="stats-section fade-in" style="margin-bottom: 20px;">
                        <h3>Today's Activity</h3>
                        <div class="activity-chart">
                `;
                for (let i = 0; i < 24; i++) {
                    const hourStr = String(i).padStart(2, '0');
                    const entry = hourData.find(h => h.hour === hourStr);
                    const count = entry ? entry.count : 0;
                    const height = Math.max(4, (count / maxCount) * 100);
                    html += `
                        <div class="chart-bar" style="height: ${height}%" title="${hourStr}:00 — ${count} events">
                            <span class="chart-bar-label">${i % 3 === 0 ? hourStr : ''}</span>
                        </div>
                    `;
                }
                html += '</div></div>';
            }

            // Detailed stats grid
            html += '<div class="stats-grid">';

            // Top Domains
            const topDomains = data.top_domains || [];
            if (topDomains.length > 0) {
                const maxDomain = Math.max(...topDomains.map(d => d.count), 1);
                html += `
                    <div class="stats-section fade-in">
                        <h3>🌐 Top Websites</h3>
                `;
                topDomains.forEach(d => {
                    const pct = (d.count / maxDomain) * 100;
                    html += `
                        <div class="stats-list-item">
                            <span class="stats-list-label">${this.escapeHtml(d.domain)}</span>
                            <span class="stats-list-value">${d.count}</span>
                            <div class="stats-bar-container"><div class="stats-bar" style="width: ${pct}%"></div></div>
                        </div>
                    `;
                });
                html += '</div>';
            }

            // Top File Types
            const topTypes = data.top_file_types || [];
            if (topTypes.length > 0) {
                const maxType = Math.max(...topTypes.map(t => t.count), 1);
                html += `
                    <div class="stats-section fade-in">
                        <h3>📁 File Types</h3>
                `;
                topTypes.forEach(t => {
                    const pct = (t.count / maxType) * 100;
                    html += `
                        <div class="stats-list-item">
                            <span class="stats-list-label">.${this.escapeHtml(t.type)}</span>
                            <span class="stats-list-value">${t.count}</span>
                            <div class="stats-bar-container"><div class="stats-bar" style="width: ${pct}%"></div></div>
                        </div>
                    `;
                });
                html += '</div>';
            }

            // Top Apps
            const topApps = data.top_apps || [];
            if (topApps.length > 0) {
                const maxApp = Math.max(...topApps.map(a => a.count), 1);
                html += `
                    <div class="stats-section fade-in">
                        <h3>🖥️ Top Apps</h3>
                `;
                topApps.forEach(a => {
                    const pct = (a.count / maxApp) * 100;
                    html += `
                        <div class="stats-list-item">
                            <span class="stats-list-label">${this.escapeHtml(a.app)}</span>
                            <span class="stats-list-value">${a.count}</span>
                            <div class="stats-bar-container"><div class="stats-bar" style="width: ${pct}%"></div></div>
                        </div>
                    `;
                });
                html += '</div>';
            }

            // Tag Distribution
            const tagDist = data.tag_distribution || [];
            if (tagDist.length > 0) {
                const maxTag = Math.max(...tagDist.map(t => t.count), 1);
                html += `
                    <div class="stats-section fade-in">
                        <h3>🏷️ Tag Distribution</h3>
                `;
                tagDist.forEach(t => {
                    const pct = (t.count / maxTag) * 100;
                    html += `
                        <div class="stats-list-item">
                            <span class="stats-list-label">${this.escapeHtml(t.tag)}</span>
                            <span class="stats-list-value">${t.count}</span>
                            <div class="stats-bar-container"><div class="stats-bar" style="width: ${pct}%"></div></div>
                        </div>
                    `;
                });
                html += '</div>';
            }

            html += '</div>'; // close stats-grid

            container.innerHTML = html;

        } catch (err) {
            container.innerHTML = `<div class="empty-state"><h3>Error loading stats</h3><p>${err.message}</p></div>`;
        }
    },

    formatNumber(n) {
        if (n >= 1000000) return (n / 1000000).toFixed(1) + 'M';
        if (n >= 1000) return (n / 1000).toFixed(1) + 'K';
        return n.toString();
    },

    escapeHtml(text) {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
};
