/**
 * Digital Memory Index — App Router & Controller
 * Manages client-side routing between pages and global state.
 */

const App = {
    currentPage: 'search',

    pages: {
        search: SearchPage,
        timeline: TimelinePage,
        stats: StatsPage,
        settings: SettingsPage,
    },

    init() {
        // Window controls
        document.getElementById('btn-minimize')?.addEventListener('click', () => window.memoryAPI.minimize());
        document.getElementById('btn-maximize')?.addEventListener('click', () => window.memoryAPI.maximize());
        document.getElementById('btn-close')?.addEventListener('click', () => window.memoryAPI.close());

        // Navigation
        document.querySelectorAll('.nav-item').forEach(item => {
            item.addEventListener('click', () => {
                const page = item.dataset.page;
                if (page) this.navigateTo(page);
            });
        });

        // Backend ready listener
        window.memoryAPI.onBackendReady(() => {
            console.log('Backend is ready');
            // Refresh current page if needed
            if (this.currentPage === 'stats') {
                StatsPage.loadStats();
            }
        });

        // Tracking status change listener
        window.memoryAPI.onTrackingStatusChanged((paused) => {
            this.updateTrackingStatus(paused);
        });

        // Initial page render
        this.navigateTo('search');

        // Check tracking status
        this.checkTrackingStatus();
    },

    navigateTo(page) {
        const pageModule = this.pages[page];
        if (!pageModule) return;

        this.currentPage = page;

        // Update nav
        document.querySelectorAll('.nav-item').forEach(item => {
            item.classList.toggle('active', item.dataset.page === page);
        });

        // Render page
        const content = document.getElementById('content');
        if (content) {
            content.innerHTML = pageModule.render();
            if (pageModule.init) {
                pageModule.init();
            }
        }
    },

    async checkTrackingStatus() {
        try {
            const paused = await window.memoryAPI.getTrackingStatus();
            this.updateTrackingStatus(paused);
        } catch (e) {
            // Backend not ready yet
        }
    },

    updateTrackingStatus(paused) {
        const dot = document.getElementById('status-dot');
        const text = document.getElementById('status-text');
        if (dot) {
            dot.className = `status-dot ${paused ? 'paused' : 'active'}`;
        }
        if (text) {
            text.textContent = paused ? 'Paused' : 'Tracking Active';
        }
    },

    showToast(message, type = 'success') {
        // Remove existing toast
        const existing = document.querySelector('.toast');
        if (existing) existing.remove();

        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.textContent = message;
        document.body.appendChild(toast);

        setTimeout(() => {
            toast.style.opacity = '0';
            toast.style.transform = 'translateY(20px)';
            toast.style.transition = 'all 0.3s ease';
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }
};

// Boot
document.addEventListener('DOMContentLoaded', () => App.init());
