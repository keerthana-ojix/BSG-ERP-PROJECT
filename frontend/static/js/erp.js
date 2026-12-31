document.addEventListener('DOMContentLoaded', function () {
    // Progress bars width from data-width
    document.querySelectorAll('.js-progress-bar[data-width]').forEach(function (bar) {
        bar.style.width = bar.getAttribute('data-width') + '%';
    });

    // Auto-dismiss alerts cleanly
    document.querySelectorAll('.alert.alert-dismissible').forEach(function (alertEl) {
        setTimeout(function () {
            if (window.bootstrap && bootstrap.Alert) {
                bootstrap.Alert.getOrCreateInstance(alertEl).close();
            } else {
                alertEl.remove();
            }
        }, 4000);
    });

    // Mobile sidebar toggle
    const toggleBtn = document.getElementById('sidebarToggle');
    const sidebar = document.getElementById('erpSidebar');
    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener('click', function () {
            sidebar.classList.toggle('show');
        });
    }

    // Highlight active sidebar link, persist open groups, and preserve scroll
    if (sidebar) {
        const savedGroups = JSON.parse(sessionStorage.getItem('erpSidebarGroups') || '{}');
        sidebar.querySelectorAll('.collapse[id]').forEach(function (col) {
            if (Object.prototype.hasOwnProperty.call(savedGroups, col.id)) {
                col.classList.toggle('show', Boolean(savedGroups[col.id]));
            }
            col.addEventListener('shown.bs.collapse', function () {
                const state = JSON.parse(sessionStorage.getItem('erpSidebarGroups') || '{}');
                state[col.id] = true;
                sessionStorage.setItem('erpSidebarGroups', JSON.stringify(state));
            });
            col.addEventListener('hidden.bs.collapse', function () {
                const state = JSON.parse(sessionStorage.getItem('erpSidebarGroups') || '{}');
                state[col.id] = false;
                sessionStorage.setItem('erpSidebarGroups', JSON.stringify(state));
            });
        });

        const currentPath = window.location.pathname;
        let activeLink = null;
        sidebar.querySelectorAll('.nav-link').forEach(function (link) {
            const href = link.getAttribute('href');
            if (href && (currentPath === href || (href !== '/' && href !== '/django-admin/' && currentPath.startsWith(href)))) {
                link.classList.add('active');
                activeLink = link;
                const parentCollapse = link.closest('.collapse');
                if (parentCollapse) {
                    parentCollapse.classList.add('show');
                }
            }
            link.addEventListener('click', function () {
                sessionStorage.setItem('erpSidebarScroll', String(sidebar.scrollTop));
            });
        });

        requestAnimationFrame(function () {
            const savedScroll = sessionStorage.getItem('erpSidebarScroll');
            if (savedScroll !== null) {
                sidebar.scrollTop = parseInt(savedScroll, 10) || 0;
            }
            if (activeLink) {
                const linkRect = activeLink.getBoundingClientRect();
                const sidebarRect = sidebar.getBoundingClientRect();
                if (linkRect.top < sidebarRect.top || linkRect.bottom > sidebarRect.bottom) {
                    activeLink.scrollIntoView({ block: 'nearest' });
                }
            }
        });
    }

    // Confirmation dialog for destructive / approval actions
    document.querySelectorAll('[data-confirm]').forEach(function (el) {
        el.addEventListener('click', function (e) {
            const msg = el.getAttribute('data-confirm') || 'Are you sure you want to proceed?';
            if (!window.confirm(msg)) e.preventDefault();
        });
    });

    // Cascading dropdowns
    document.querySelectorAll('select[data-cascade-url]').forEach(function (parentSelect) {
        parentSelect.addEventListener('change', function () {
            const target = document.querySelector(parentSelect.getAttribute('data-cascade-target'));
            const url = parentSelect.getAttribute('data-cascade-url');
            const param = parentSelect.getAttribute('data-cascade-param') || 'parent_id';
            if (!target) return;
            const val = parentSelect.value;
            target.innerHTML = '<option value="">All / Select</option>';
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
