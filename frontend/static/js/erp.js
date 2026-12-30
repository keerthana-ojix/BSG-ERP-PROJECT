document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('.js-progress-bar[data-width]').forEach(function (bar) {
        bar.style.width = bar.getAttribute('data-width') + '%';
    });
    document.querySelectorAll('.alert.alert-dismissible').forEach(function (alertEl) {
        setTimeout(function () {
            if (window.bootstrap && bootstrap.Alert) {
                bootstrap.Alert.getOrCreateInstance(alertEl).close();
            } else {
                alertEl.remove();
            }
        }, 3500);
    });
    const toggleBtn = document.getElementById('sidebarToggle');
    const sidebar = document.getElementById('erpSidebar');
    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener('click', function () {
            sidebar.classList.toggle('show');
        });
    }

    // Highlight active sidebar link & preserve sidebar scroll position across page loads
    if (sidebar) {
        const savedScroll = sessionStorage.getItem('erpSidebarScroll');
        if (savedScroll !== null) {
            sidebar.scrollTop = parseInt(savedScroll, 10) || 0;
        }
        const currentPath = window.location.pathname;
        sidebar.querySelectorAll('.nav-link').forEach(function (link) {
            const href = link.getAttribute('href');
            if (href && (currentPath === href || (href !== '/' && currentPath.startsWith(href)))) {
                link.classList.add('active');
            }
            link.addEventListener('click', function () {
                sessionStorage.setItem('erpSidebarScroll', String(sidebar.scrollTop));
            });
        });
    }

    document.querySelectorAll('[data-confirm]').forEach(function (el) {
        el.addEventListener('click', function (e) {
            const msg = el.getAttribute('data-confirm') || 'Are you sure you want to proceed?';
            if (!window.confirm(msg)) e.preventDefault();
        });
    });

    document.querySelectorAll('select[data-cascade-url]').forEach(function (parentSelect) {
        parentSelect.addEventListener('change', function () {
            const target = document.querySelector(parentSelect.getAttribute('data-cascade-target'));
            const url = parentSelect.getAttribute('data-cascade-url');
            const param = parentSelect.getAttribute('data-cascade-param') || 'parent_id';
            if (!target) return;
            const val = parentSelect.value;
            target.innerHTML = '<option value="">---------</option>';
            if (!val) return;
            fetch(`${url}?${encodeURIComponent(param)}=${encodeURIComponent(val)}`)
                .then(res => res.json())
                .then(data => {
                    (data.results || []).forEach(item => {
                        const opt = document.createElement('option');
                        opt.value = item.id;
                        opt.textContent = item.name;
                        target.appendChild(opt);
                    });
                });
        });
    });
});
