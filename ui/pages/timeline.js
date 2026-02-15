/**
 * Digital Memory Index — Timeline Page
 */

const TimelinePage = {
    currentDate: null,

    render() {
        const today = new Date().toISOString().split('T')[0];
        this.currentDate = today;

        return `
            <div class="timeline-page">
                <div class="timeline-header fade-in">
                    <h2>Timeline</h2>
                    <div class="date-picker">
                        <button class="date-nav-btn" id="date-prev" title="Previous Day">
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="15,18 9,12 15,6"/></svg>
                        </button>
                        <input type="date" id="date-input" value="${today}"/>
                        <button class="date-nav-btn" id="date-next" title="Next Day">
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="9,6 15,12 9,18"/></svg>
                        </button>
                    </div>
                </div>
                <div id="timeline-content">
                    <div class="loading"><div class="spinner"></div><span class="loading-text">Loading timeline...</span></div>
                </div>
            </div>
        `;
    },

    init() {
        const dateInput = document.getElementById('date-input');
        const prevBtn = document.getElementById('date-prev');
        const nextBtn = document.getElementById('date-next');

        dateInput?.addEventListener('change', () => {
            this.currentDate = dateInput.value;
            this.loadTimeline();
        });

        prevBtn?.addEventListener('click', () => {
            const d = new Date(this.currentDate);
            d.setDate(d.getDate() - 1);
            this.currentDate = d.toISOString().split('T')[0];
            dateInput.value = this.currentDate;
            this.loadTimeline();
        });

        nextBtn?.addEventListener('click', () => {
            const d = new Date(this.currentDate);
            d.setDate(d.getDate() + 1);
            this.currentDate = d.toISOString().split('T')[0];
            dateInput.value = this.currentDate;
            this.loadTimeline();
        });

        this.loadTimeline();
    },

    async loadTimeline() {
        const container = document.getElementById('timeline-content');
        if (!container) return;

        container.innerHTML = `<div class="loading"><div class="spinner"></div><span class="loading-text">Loading timeline...</span></div>`;

        try {
            const data = await window.memoryAPI.getTimeline(this.currentDate);

            if (data.error) {
                container.innerHTML = `<div class="empty-state"><div class="empty-state-icon">⚡</div><h3>Backend connecting...</h3><p>Please wait a moment for the backend to start.</p></div>`;
                return;
            }

            const grouped = data.grouped || {};
            const total = data.total || 0;

            if (total === 0) {
                container.innerHTML = `
                    <div class="empty-state fade-in">
                        <div class="empty-state-icon">📭</div>
                        <h3>No activity recorded</h3>
                        <p>No events were tracked for this date. Make sure tracking is active and try a different day.</p>
                    </div>
                `;
                return;
            }

            let html = '<div class="stagger">';

            const sections = [
                { key: 'morning', label: 'Morning', icon: '🌅', range: '5:00 AM — 11:59 AM' },
                { key: 'afternoon', label: 'Afternoon', icon: '☀️', range: '12:00 PM — 4:59 PM' },
                { key: 'evening', label: 'Evening', icon: '🌇', range: '5:00 PM — 8:59 PM' },
                { key: 'night', label: 'Night', icon: '🌙', range: '9:00 PM — 4:59 AM' },
            ];

            for (const section of sections) {
                const events = grouped[section.key] || [];
                if (events.length === 0) continue;

                html += `
                    <div class="timeline-section">
                        <div class="timeline-section-header">
                            <span class="timeline-section-icon">${section.icon}</span>
                            <h3>${section.label}</h3>
                            <span class="timeline-section-count">${events.length} events</span>
                        </div>
                `;

                const typeIcons = { file: '📄', clipboard: '📋', browser: '🌐', screenshot: '📸' };

                events.forEach(event => {
                    const timeStr = this.formatTime(event.timestamp);
                    const icon = typeIcons[event.type] || '📄';
                    html += `
                        <div class="timeline-event">
                            <div class="timeline-event-dot ${event.type}">${icon}</div>
                            <div class="timeline-event-content">
                                <div class="timeline-event-time">${timeStr}</div>
                                <div class="timeline-event-title">${this.escapeHtml(event.title)}</div>
                                <div class="timeline-event-detail">${this.escapeHtml(event.detail || '')}</div>
                            </div>
                        </div>
                    `;
                });

                html += '</div>';
            }

            html += '</div>';
            container.innerHTML = html;

        } catch (err) {
            container.innerHTML = `<div class="empty-state"><h3>Error loading timeline</h3><p>${err.message}</p></div>`;
        }
    },

    formatTime(ts) {
        if (!ts) return '';
        try {
            const d = new Date(ts);
            return d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', hour12: true });
        } catch (e) {
            return ts.substring(11, 16);
        }
    },

    escapeHtml(text) {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
};
