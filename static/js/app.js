document.addEventListener('DOMContentLoaded', function() {
    const root = document.documentElement;
    const themeToggle = document.getElementById('themeToggle');
    const sidebar = document.getElementById('sidebar');
    const overlay = document.getElementById('sidebarOverlay');
    const hamburger = document.getElementById('hamburger');
    const sidebarClose = document.getElementById('sidebarClose');
    const sidebarCollapse = document.getElementById('sidebarCollapse');
    const mainWrapper = document.getElementById('mainWrapper');

    function applyThemeIcon() {
        if (!themeToggle) return;
        const isDark = root.getAttribute('data-theme') === 'dark';
        themeToggle.textContent = isDark ? '☀️' : '🌙';
        const meta = document.querySelector('meta[name="theme-color"]');
        if (meta) meta.setAttribute('content', isDark ? '#0b0d12' : '#ffffff');
    }

    if (themeToggle) {
        applyThemeIcon();
        themeToggle.addEventListener('click', function() {
            const current = root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
            const next = current === 'dark' ? 'light' : 'dark';
            root.setAttribute('data-theme', next);
            try { localStorage.setItem('theme', next); } catch (e) {}
            applyThemeIcon();
        });
    }

    function openSidebar() {
        if (sidebar) sidebar.classList.add('open');
        if (overlay) overlay.classList.add('show');
        document.body.style.overflow = 'hidden';
    }

    function closeSidebar() {
        if (sidebar) sidebar.classList.remove('open');
        if (overlay) overlay.classList.remove('show');
        document.body.style.overflow = '';
    }

    if (hamburger) hamburger.addEventListener('click', openSidebar);
    if (sidebarClose) sidebarClose.addEventListener('click', closeSidebar);
    if (overlay) overlay.addEventListener('click', closeSidebar);

    function applyCollapsed(collapsed) {
        if (!sidebar || !mainWrapper) return;
        sidebar.classList.toggle('collapsed', collapsed);
        mainWrapper.classList.toggle('sidebar-collapsed', collapsed);
        if (sidebarCollapse) {
            sidebarCollapse.textContent = collapsed ? '⟷' : '⟷ جمع کردن منو';
            sidebarCollapse.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
        }
    }

    try {
        applyCollapsed(localStorage.getItem('sidebarCollapsed') === '1');
    } catch (e) {
        applyCollapsed(false);
    }

    if (sidebarCollapse) {
        sidebarCollapse.addEventListener('click', function() {
            const next = !sidebar.classList.contains('collapsed');
            applyCollapsed(next);
            try { localStorage.setItem('sidebarCollapsed', next ? '1' : '0'); } catch (e) {}
        });
    }

    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') closeSidebar();
        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'b' && sidebar) {
            e.preventDefault();
            if (window.matchMedia('(min-width: 1024px)').matches) {
                sidebarCollapse && sidebarCollapse.click();
            } else if (sidebar.classList.contains('open')) {
                closeSidebar();
            } else {
                openSidebar();
            }
        }
    });

    document.querySelectorAll('.alert-dismissible').forEach(function(alert) {
        setTimeout(function() {
            alert.style.opacity = '0';
            alert.style.transform = 'translateY(-10px)';
            setTimeout(function() { alert.remove(); }, 300);
        }, 5000);
    });

    const costInputs = document.querySelectorAll('[data-cost-calc]');
    costInputs.forEach(function(input) {
        const rate = parseFloat(input.dataset.costCalc);
        const target = document.getElementById(input.dataset.costTarget);
        if (target) {
            input.addEventListener('input', function() {
                const val = parseInt(this.value, 10) || 0;
                target.textContent = (val * rate).toLocaleString('fa');
            });
        }
    });
});

function escapeHtml(value) {
    return String(value == null ? '' : value)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}
