document.addEventListener('DOMContentLoaded', function() {
    // ---------- تغییر پوسته (روشن/تاریک) ----------
    const themeToggle = document.getElementById('themeToggle');
    function applyThemeIcon() {
        if (!themeToggle) return;
        const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
        themeToggle.textContent = isDark ? '☀️' : '🌙';
    }
    if (themeToggle) {
        applyThemeIcon();
        themeToggle.addEventListener('click', function() {
            const current = document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
            const next = current === 'dark' ? 'light' : 'dark';
            document.documentElement.setAttribute('data-theme', next);
            try { localStorage.setItem('theme', next); } catch (e) {}
            applyThemeIcon();
        });
    }

    const sidebar = document.getElementById('sidebar');
    const overlay = document.getElementById('sidebarOverlay');
    const hamburger = document.getElementById('hamburger');
    const sidebarClose = document.getElementById('sidebarClose');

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

    // Auto-dismiss alerts
    document.querySelectorAll('.alert-dismissible').forEach(function(alert) {
        setTimeout(function() {
            alert.style.opacity = '0';
            alert.style.transform = 'translateY(-10px)';
            setTimeout(function() { alert.remove(); }, 300);
        }, 5000);
    });

    // Cost calculator
    const costInputs = document.querySelectorAll('[data-cost-calc]');
    costInputs.forEach(function(input) {
        const rate = parseFloat(input.dataset.costCalc);
        const target = document.getElementById(input.dataset.costTarget);
        if (target) {
            input.addEventListener('input', function() {
                const val = parseInt(this.value) || 0;
                target.textContent = (val * rate).toLocaleString('fa');
            });
        }
    });
});