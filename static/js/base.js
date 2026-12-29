// base.js - global site JS

document.addEventListener('DOMContentLoaded', function () {
    const sidebar = document.querySelector('.side-nav');
    const toggle = document.querySelector('.side-nav-toggle');

    if (!sidebar || !toggle) return;

    const STORAGE_KEY = 'sideNavCollapsed';
    const isSmallScreen = window.innerWidth <= 1400;

    // Determine initial state:
    // - Small screens default to collapsed unless user explicitly opened it
    // - Large screens default to open unless user explicitly closed it
    function shouldStartCollapsed() {
        const stored = localStorage.getItem(STORAGE_KEY);
        if (stored !== null) return stored === 'true';
        return isSmallScreen;
    }

    function setCollapsed(collapsed) {
        if (collapsed) {
            sidebar.classList.add('collapsed');
            toggle.classList.add('collapsed');
            toggle.title = 'Expand navigation';
            toggle.setAttribute('aria-label', 'Expand navigation');
            toggle.setAttribute('aria-expanded', 'false');
            toggle.textContent = '\u203A'; // ›
        } else {
            sidebar.classList.remove('collapsed');
            toggle.classList.remove('collapsed');
            toggle.title = 'Collapse navigation';
            toggle.setAttribute('aria-label', 'Collapse navigation');
            toggle.setAttribute('aria-expanded', 'true');
            toggle.textContent = '\u2039'; // ‹
        }
        localStorage.setItem(STORAGE_KEY, collapsed);
    }

    // Apply initial state without transition flash
    sidebar.style.transition = 'none';
    toggle.style.transition = 'none';
    setCollapsed(shouldStartCollapsed());

    // Re-enable transitions after initial paint
    requestAnimationFrame(() => {
        requestAnimationFrame(() => {
            sidebar.style.transition = '';
            toggle.style.transition = '';
        });
    });

    // Toggle on click
    toggle.addEventListener('click', function () {
        const isCollapsed = sidebar.classList.contains('collapsed');
        setCollapsed(!isCollapsed);
    });
});

// Expansion switch (templates/includes/expansion_switch.html): remember the choice in a cookie for a year, then
// reload, since the server builds the filtered page
document.addEventListener('click', function (event) {
    const button = event.target.closest('[data-expansion-view]');
    if (!button) return;
    const container = button.closest('[data-expansion-cookie]');
    if (!container) return;
    const secure = window.location.protocol === 'https:' ? '; Secure' : '';
    document.cookie = container.dataset.expansionCookie + '=' + encodeURIComponent(button.dataset.expansionView)
        + '; path=/; max-age=31536000; SameSite=Lax' + secure;
    window.location.reload();
});

// The sticky sidebars sit just under the sticky navbar (static/css/main.css .side-nav-inner), so keep --navbar-height
// equal to the navbar's real height: it changes with the screen width and when the mobile menu opens
(function () {
    const navbar = document.querySelector('nav.navbar');
    if (!navbar) return;
    const update = function () {
        document.documentElement.style.setProperty('--navbar-height', navbar.offsetHeight + 'px');
    };
    update();
    if ('ResizeObserver' in window) new ResizeObserver(update).observe(navbar);
    else window.addEventListener('resize', update);
})();

// A spell's Scroll source panel (spells/templates/spells/includes/scroll_source.html) is a <details>: close it on a
// click outside it or on Escape, as a popover would
document.addEventListener('click', function (event) {
    document.querySelectorAll('details.spell-source-detail[open]').forEach(function (detail) {
        if (!detail.contains(event.target)) detail.removeAttribute('open');
    });
});
document.addEventListener('keydown', function (event) {
    if (event.key !== 'Escape') return;
    document.querySelectorAll('details.spell-source-detail[open]').forEach(function (detail) {
        detail.removeAttribute('open');
        detail.querySelector('summary').focus();
    });
});
