/**
 * Digital Memory Index — Search Page
 */

const SearchPage = {
    render() {
        return `
            <div class="search-page">
                <div class="search-hero fade-in">
                    <h1>Memory Index</h1>
                    <p>Search your digital past with natural language</p>
                </div>

                <div class="search-bar-container fade-in">
                    <div class="search-bar">
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                            <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
                        </svg>
                        <input type="text" id="search-input" placeholder="What are you looking for?" autocomplete="off" spellcheck="false"/>
                        <button class="search-btn" id="search-btn">Search</button>
                    </div>

                    <div class="search-hints">
                        <span class="search-hint" data-query="python error yesterday">python error yesterday</span>
                        <span class="search-hint" data-query="youtube video today">youtube video today</span>
                        <span class="search-hint" data-query="code I copied">code I copied</span>
                        <span class="search-hint" data-query="pdf documents this week">pdf documents this week</span>
                    </div>
                </div>

                <div class="search-results" id="search-results" style="display:none"></div>
            </div>
        `;
    },

    init() {
        const input = document.getElementById('search-input');
        const btn = document.getElementById('search-btn');
        const hints = document.querySelectorAll('.search-hint');

        if (!input || !btn) return;

        const doSearch = () => {
            const query = input.value.trim();
            if (query) this.performSearch(query);
        };

        btn.addEventListener('click', doSearch);
        input.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') doSearch();
        });

        hints.forEach(hint => {
            hint.addEventListener('click', () => {
                input.value = hint.dataset.query;
                this.performSearch(hint.dataset.query);
            });
        });

        // Focus search input
        setTimeout(() => input.focus(), 100);
    },

    async performSearch(query) {
        const container = document.getElementById('search-results');
        if (!container) return;

        container.style.display = 'block';
        container.innerHTML = `<div class="loading"><div class="spinner"></div><span class="loading-text">Searching your memory...</span></div>`;

        try {
            const data = await window.memoryAPI.search(query);

            if (data.error) {
                container.innerHTML = `
                    <div class="no-results">
                        <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="12" cy="12" r="10"/><path d="M12 8v4M12 16h.01"/></svg>
                        <h3>Connection Error</h3>
                        <p>Backend is starting up. Please try again in a moment.</p>
                    </div>
                `;
                return;
            }

            const results = data.results || [];

            if (results.length === 0) {
                container.innerHTML = `
                    <div class="no-results fade-in">
                        <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
                        <h3>No results found</h3>
                        <p>Try different keywords or check if tracking is active.</p>
                    </div>
                `;
                return;
            }

            const typeIcons = {
                file: '📄',
                clipboard: '📋',
                browser: '🌐',
                screenshot: '📸',
            };

            let html = `
                <div class="search-results-header fade-in">
                    <h3>Results</h3>
                    <span>${results.length} found</span>
                </div>
                <div class="stagger">
            `;

            results.forEach(r => {
                const icon = typeIcons[r.type] || '📄';
                const time = this.formatTimestamp(r.timestamp);
                html += `
                    <div class="result-card">
                        <div class="result-icon ${r.type}">${icon}</div>
                        <div class="result-body">
                            <div class="result-title">${this.escapeHtml(r.title)}</div>
                            <div class="result-preview">${this.escapeHtml(r.preview)}</div>
                            <div class="result-meta">
                                <span class="result-tag">${r.type}</span>
                                <span>${time}</span>
                            </div>
                        </div>
                    </div>
                `;
            });

            html += '</div>';
            container.innerHTML = html;

        } catch (err) {
            container.innerHTML = `
                <div class="no-results">
                    <h3>Error</h3>
                    <p>${err.message || 'An unexpected error occurred.'}</p>
                </div>
            `;
        }
    },

    formatTimestamp(ts) {
        if (!ts) return '';
        try {
            const d = new Date(ts);
            const now = new Date();
            const diffMs = now - d;
            const diffMins = Math.floor(diffMs / 60000);

            if (diffMins < 1) return 'Just now';
            if (diffMins < 60) return `${diffMins}m ago`;

            const diffHours = Math.floor(diffMins / 60);
            if (diffHours < 24) return `${diffHours}h ago`;

            const diffDays = Math.floor(diffHours / 24);
            if (diffDays < 7) return `${diffDays}d ago`;

            return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
        } catch (e) {
            return ts.substring(0, 10);
        }
    },

    escapeHtml(text) {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
};
