/*
 * Item tooltips for every page.
 *
 * Any element with class "tooltip-link" and data-url="<item id>" shows that item's stats on hover:
 *     <a href="/items/view/1001" class="tooltip-link" data-url="1001">Cloth Cap</a>
 *
 * Uses tippy's delegate(), so links added after page load (DataTables pages, AJAX results) work too.
 * Loaded once from templates/base.html after Popper and Tippy.
 */
(function () {
    if (typeof window.tippy === 'undefined' || typeof window.tippy.delegate !== 'function') {
        return;  // Tippy failed to load (e.g. CDN blocked); leave links as plain links
    }

    const cache = new Map();  // item id -> tooltip HTML, for the life of the page

    function loadItem(itemId) {
        if (cache.has(itemId)) {
            return Promise.resolve(cache.get(itemId));
        }
        // Trailing slash matches the route, so there is no APPEND_SLASH redirect
        return fetch('/items/api/' + encodeURIComponent(itemId) + '/')
            .then(function (response) {
                if (response.status === 404) {
                    throw new Error('Item not found');
                }
                if (!response.ok) {
                    throw new Error('Failed to load item (HTTP ' + response.status + ')');
                }
                return response.text();
            })
            .then(function (html) {
                cache.set(itemId, html);
                return html;
            });
    }

    window.tippy.delegate(document.body, {
        target: '.tooltip-link',
        content: 'Loading...',
        allowHTML: true,
        interactive: true,
        placement: 'right',
        theme: 'item',
        touch: 'hold',
        maxWidth: '90vw',
        appendTo: function () { return document.body; },
        zIndex: 99999,
        popperOptions: {
            strategy: 'fixed',
            modifiers: [
                {name: 'preventOverflow', options: {boundary: document.body, padding: 8}},
                {name: 'flip', options: {padding: 8, fallbackPlacements: ['left', 'bottom', 'top']}}
            ]
        },
        onShow: function (instance) {
            const itemId = instance.reference.dataset.url;
            if (!itemId) {
                return false;  // No item id: don't show an empty tooltip
            }
            loadItem(itemId)
                .then(function (html) { instance.setContent(html); })
                .catch(function (error) {
                    // Error text is ours, not server HTML, so set it as plain text
                    const message = document.createElement('div');
                    message.className = 'p-2 rounded bg-dark text-light';  // the item theme's box is transparent
                    message.textContent = error.message;
                    instance.setContent(message);
                });
        }
    });

    // A DataTables redraw (paging, sorting, filtering) removes rows while their tooltip may be open.
    // The link never gets a mouseleave, so the tooltip would stay on screen: hide them all instead.
    if (window.jQuery) {
        window.jQuery(document).on('draw.dt', function () {
            window.tippy.hideAll({duration: 0});
        });
    }
})();
