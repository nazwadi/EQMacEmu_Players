// The zone reference page's enhancements (zones/templates/zones/view_zone.html). The page is complete without them:
// every row is in the HTML, every coordinate is a link to a permanent address (?loc=y,x,z#map) that the server marks.
// This adds, with JavaScript only:
// - "What's in this zone?" as tabs (ARIA tablist, arrow keys); an address whose fragment is a part or a row in it
//   (#npcs, #npc-123, #spawn-45...) opens its tab, and choosing a tab puts the tab's fragment in the address
// - one filter box above each long table (data-filter), with "Showing n of N"; hidden in print, which prints every row
// - sorting by a column (a button in each header; numbers sort as numbers, by a cell's data-sort when it has one)
// - a small map when a /loc or an NPC's pin is clicked: the zone's outline from its map files, with an X at the
//   /loc or at each of the NPC's spawn points (no page load); Esc, the × or a click elsewhere closes it
// - "Show on the large map" in it marks the same on the interactive map (static/leafmap.js's window.zoneMap), puts
//   the permanent ?loc= or ?npc= address in the location bar, and says what is marked above the map, with a Clear
// - "Dropped by" lists folded into <details> open for printing
(function () {
    'use strict'

    const FILTER_MIN_ROWS = 20

    // -- filters ------------------------------------------------------------------------------------------------
    const filters = new Map()  // table -> {apply(predicate, label), clear()}

    function setUpFilter(table) {
        const body = table.tBodies[0]
        if (!body || body.rows.length < FILTER_MIN_ROWS) {
            return
        }
        const rows = Array.from(body.rows)
        const texts = rows.map(row => row.textContent.toLowerCase())
        const what = table.dataset.filter
        const id = 'filter-' + Math.random().toString(36).slice(2, 8)

        const box = document.createElement('div')
        box.className = 'zone-filter no-print'
        box.innerHTML = '<label class="zone-filter-label" for="' + id + '"></label>' +
            '<input type="search" class="form-control form-control-sm zone-filter-input" id="' + id + '">' +
            '<span class="zone-filter-status" aria-live="polite"></span>' +
            '<button type="button" class="btn btn-link btn-sm zone-filter-clear" hidden>Clear</button>'
        box.querySelector('label').textContent = 'Filter these ' + rows.length + ' ' + what
        const input = box.querySelector('input')
        const status = box.querySelector('.zone-filter-status')
        const clearButton = box.querySelector('button')
        input.setAttribute('aria-controls', table.id || (table.id = id + '-table'))
        table.parentNode.insertBefore(box, table)

        function show(predicate, label) {
            let shown = 0
            rows.forEach((row, i) => {
                const keep = predicate(row, texts[i])
                row.hidden = !keep
                if (keep) shown++
            })
            const filtered = shown !== rows.length || label
            status.textContent = filtered ? 'Showing ' + shown + ' of ' + rows.length + (label ? ' · ' + label : '') : ''
            clearButton.hidden = !filtered
        }

        function byText() {
            const words = input.value.toLowerCase().split(/\s+/).filter(Boolean)
            show((row, text) => words.every(word => text.includes(word)), '')
        }

        input.addEventListener('input', byText)
        input.addEventListener('keydown', event => {
            if (event.key === 'Escape') {
                input.value = ''
                byText()
            }
        })
        clearButton.addEventListener('click', () => {
            input.value = ''
            byText()
            input.focus()
        })
        filters.set(table, {
            apply(predicate, label) {
                input.value = ''
                show(predicate, label)
            }
        })
    }

    // -- sorting ------------------------------------------------------------------------------------------------
    function sortKey(cell, numeric) {
        if (!cell) return numeric ? -Infinity : ''
        const raw = cell.dataset.sort !== undefined ? cell.dataset.sort : cell.textContent.trim()
        if (!numeric) return raw.toLowerCase()
        const number = parseFloat(String(raw).replace(/,/g, ''))
        return Number.isNaN(number) ? -Infinity : number
    }

    function setUpSorting(table) {
        const head = table.tHead
        const body = table.tBodies[0]
        if (!head || !body || body.rows.length < 2) return
        const headers = Array.from(head.rows[0].cells)
        headers.forEach((th, column) => {
            const button = document.createElement('button')
            button.type = 'button'
            button.className = 'zone-sort'
            while (th.firstChild) button.appendChild(th.firstChild)
            th.appendChild(button)
            th.setAttribute('aria-sort', 'none')
            button.addEventListener('click', () => {
                const ascending = th.getAttribute('aria-sort') !== 'ascending'
                const numeric = th.dataset.sortType === 'num'
                headers.forEach(other => other.setAttribute('aria-sort', 'none'))
                th.setAttribute('aria-sort', ascending ? 'ascending' : 'descending')
                const rows = Array.from(body.rows)
                const keys = new Map(rows.map(row => [row, sortKey(row.cells[column], numeric)]))
                rows.sort((a, b) => {
                    const x = keys.get(a), y = keys.get(b)
                    const order = x < y ? -1 : x > y ? 1 : 0
                    return ascending ? order : -order
                })
                rows.forEach(row => body.appendChild(row))
            })
        })
    }

    // -- tabs: "What's in this zone?" --------------------------------------------------------------------------
    const tabsets = []  // {panels, tabs, select(panel, updateAddress)}

    function setUpTabs(container) {
        const panels = Array.from(container.querySelectorAll(':scope > .zone-panel'))
        if (panels.length < 2) return
        const list = document.createElement('div')
        list.className = 'zone-tablist'
        list.setAttribute('role', 'tablist')
        list.setAttribute('aria-label', container.dataset.tabsLabel || 'Parts')
        const tabs = panels.map(panel => {
            const title = panel.querySelector('.zone-panel-title')
            const tab = document.createElement('button')
            tab.type = 'button'
            tab.className = 'zone-tab'
            tab.id = 'tab-' + panel.id
            tab.setAttribute('role', 'tab')
            tab.setAttribute('aria-controls', panel.id)
            tab.textContent = title ? title.textContent : panel.id
            panel.setAttribute('role', 'tabpanel')
            panel.setAttribute('aria-labelledby', tab.id)
            panel.tabIndex = 0
            list.appendChild(tab)
            return tab
        })
        container.insertBefore(list, container.firstChild)
        container.classList.add('zone-tabs-on')

        function select(panel, updateAddress) {
            panels.forEach((p, i) => {
                const on = p === panel
                p.hidden = !on
                tabs[i].setAttribute('aria-selected', on ? 'true' : 'false')
                tabs[i].tabIndex = on ? 0 : -1
            })
            if (updateAddress) {
                const url = new URL(window.location.href)
                url.hash = panel.id
                history.replaceState(null, '', url)
            }
        }

        tabs.forEach((tab, i) => {
            tab.addEventListener('click', () => select(panels[i], true))
            tab.addEventListener('keydown', event => {
                const last = tabs.length - 1
                const to = {ArrowRight: i === last ? 0 : i + 1, ArrowLeft: i === 0 ? last : i - 1, Home: 0, End: last}[event.key]
                if (to === undefined) return
                event.preventDefault()
                tabs[to].focus()
                select(panels[to], true)
            })
        })
        const set = {panels, tabs, select}
        tabsets.push(set)
        select(panels[0], false)
    }

    // Open the tab an element is in (a part, or a row in one); true when it was hidden
    function revealTab(element) {
        for (const set of tabsets) {
            const panel = set.panels.find(p => p === element || p.contains(element))
            if (panel) {
                const hidden = panel.hidden
                set.select(panel, false)
                return hidden
            }
        }
        return false
    }

    function targetOf(hash) {
        if (!hash || hash.length < 2) return null
        try {
            return document.getElementById(decodeURIComponent(hash.slice(1)))
        } catch (e) {
            return null
        }
    }

    function revealHash(scroll) {
        const target = targetOf(window.location.hash)
        if (target && revealTab(target) && scroll) target.scrollIntoView({behavior: 'instant'})
    }

    // A link to a row in a hidden tab: open the tab before the browser follows the link
    document.addEventListener('click', event => {
        const link = event.target.closest('a[href*="#"]')
        if (!link || link.origin !== window.location.origin || link.pathname !== window.location.pathname ||
            link.search !== window.location.search) return
        const target = targetOf(link.hash)
        if (target) revealTab(target)
    }, true)
    window.addEventListener('hashchange', () => revealHash(true))

    // -- the interactive map: an NPC's spawn points --------------------------------------------------------------
    function parseLoc(text) {
        const parts = (text || '').split(',').map(Number)
        if (parts.length < 2 || parts.some(Number.isNaN)) return null
        return {y: parts[0], x: parts[1], z: parts.length > 2 ? parts[2] : null}
    }

    function setAddress(query) {
        const url = new URL(window.location.href)
        url.search = query
        url.hash = 'map'
        history.replaceState(null, '', url)
    }

    function showMap() {
        const map = document.getElementById('map')
        if (map) map.scrollIntoView({block: 'start'})
    }

    function spawnRows(npcId) {
        const table = document.getElementById('spawn-table')
        if (!table) return []
        return Array.from(table.tBodies[0].rows).filter(row => (row.dataset.npcs || '').split(' ').includes(npcId))
    }

    function npcPoints(npcId, name) {
        // an NPC's spawn points, in /loc, from the spawn point table's rows
        return spawnRows(npcId).map(row => {
            const link = row.querySelector('a.zone-loc')
            const point = link && parseLoc(link.dataset.loc)
            if (point) point.label = name + ' · spawn point ' + row.id.replace('spawn-', '')
            return point
        }).filter(Boolean)
    }

    // "Marked on the map: … Clear" above the large map, for what it marks; Clear takes the marks and the address off
    function showMarkedNote(text) {
        const area = document.getElementById('map')
        if (!area) return
        let note = document.getElementById('marked')
        if (!note) {
            note = document.createElement('p')
            note.className = 'zone-marked'
            note.id = 'marked'
            area.prepend(note)
        }
        note.textContent = 'Marked on the map: ' + text + '. '
        const clear = document.createElement('a')
        clear.href = window.location.pathname + '#map'
        clear.textContent = 'Clear'
        note.appendChild(clear)
    }

    function clearMarks() {
        if (window.zoneMap) window.zoneMap.clear()
        const note = document.getElementById('marked')
        if (note) note.remove()
        const figure = document.querySelector('.zone-locmap-page')  // the no-JavaScript drawing of a /loc asked for
        if (figure) figure.remove()
        history.replaceState(null, '', window.location.pathname + '#map')
    }

    function markNpc(npcId, name) {
        if (!window.zoneMap) return false
        window.zoneMap.mark(npcPoints(npcId, name), {label: 'spawn points of ' + name, fit: true})
        setAddress('npc=' + npcId)
        showMarkedNote('spawn points of ' + name)
        showMap()
        return true
    }

    function markOnMap(link) {
        const point = parseLoc(link.dataset.loc)
        if (!point || !window.zoneMap) return false
        point.label = locLabel(link)
        window.zoneMap.mark([point], {fit: false})
        setAddress('loc=' + link.dataset.loc)
        showMarkedNote((point.label ? point.label + ', ' : '') + '/loc ' + link.dataset.loc.split(',').join(', '))
        showMap()
        return true
    }

    // -- a /loc's small map ----------------------------------------------------------------------------------------
    // The zone's outline: the base map file's lines (the other files' when it has none), in the files' own x and y,
    // which are the map's screen coordinates (a /loc y, x is at -x, -y), as static/leafmap.js draws them
    const SVG = 'http://www.w3.org/2000/svg'
    let outline = null

    function mapFileUrls() {
        const element = document.getElementById('map-file-urls')
        return element ? JSON.parse(element.textContent) : []
    }

    function parseOutline(text) {
        let d = '', last = null, minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity
        text.split('\n').forEach(line => {
            line = line.trim()
            if (line.charAt(0) !== 'L') return
            const v = line.slice(1).split(',').slice(0, 6).map(p => Math.round(parseFloat(p)))
            if (v.length < 6 || v.some(Number.isNaN)) return
            const [x1, y1, , x2, y2] = v
            if (!last || last[0] !== x1 || last[1] !== y1) d += 'M' + x1 + ' ' + y1
            d += 'L' + x2 + ' ' + y2
            last = [x2, y2]
            minX = Math.min(minX, x1, x2); maxX = Math.max(maxX, x1, x2)
            minY = Math.min(minY, y1, y2); maxY = Math.max(maxY, y1, y2)
        })
        return d ? {d, box: [minX, minY, maxX - minX || 1, maxY - minY || 1]} : null
    }

    function loadOutline() {
        if (!outline) {
            const urls = mapFileUrls()
            const isBase = url => !/_[123](\.[0-9a-f]+)?\.txt$/.test(url.split('?')[0])
            const read = list => Promise.all(list.map(url => fetch(url).then(r => r.ok ? r.text() : '')
                .catch(() => ''))).then(texts => parseOutline(texts.join('\n')))
            outline = read(urls.filter(isBase)).then(found => found || read(urls.filter(url => !isBase(url))))
        }
        return outline
    }

    function locLabel(link) {
        // name the point after the map label it is, or its row (the NPC, item, merchant or zone line)
        if (link.dataset.label) return link.dataset.label
        const row = link.closest('tr')
        const named = row && row.querySelector('td a:not(.zone-loc)')
        return named ? named.textContent.trim() : ''
    }

    function locSvg(found, points) {
        const [minX, minY, width, height] = found.box
        const xs = points.map(p => -p.x), ys = points.map(p => -p.y)
        const lowX = Math.min(minX, ...xs), lowY = Math.min(minY, ...ys)
        const highX = Math.max(minX + width, ...xs), highY = Math.max(minY + height, ...ys)
        const size = Math.max(highX - lowX, highY - lowY, 1)
        const margin = size * 0.04, arm = size * 0.03
        const svg = document.createElementNS(SVG, 'svg')
        svg.setAttribute('viewBox', [lowX - margin, lowY - margin, highX - lowX + 2 * margin,
            highY - lowY + 2 * margin].join(' '))
        svg.setAttribute('aria-hidden', 'true')
        const path = document.createElementNS(SVG, 'path')
        path.setAttribute('d', found.d)
        path.setAttribute('class', 'zone-locmap-outline')
        path.setAttribute('vector-effect', 'non-scaling-stroke')
        svg.append(path)
        points.forEach(p => {
            const px = -p.x, py = -p.y
            const x = document.createElementNS(SVG, 'path')
            x.setAttribute('d', `M${px - arm} ${py - arm}L${px + arm} ${py + arm}M${px - arm} ${py + arm}L${px + arm} ${py - arm}`)
            x.setAttribute('class', 'zone-locmap-x')
            x.setAttribute('vector-effect', 'non-scaling-stroke')
            svg.append(x)
        })
        return svg
    }

    let popup = null  // {element, link}

    function closePopup(returnFocus) {
        if (!popup) return
        const {element, link} = popup
        popup = null
        element.remove()
        link.setAttribute('aria-expanded', 'false')
        if (returnFocus) link.focus()
    }

    function placePopup(element, link) {
        const parent = element.offsetParent || document.body
        const box = parent.getBoundingClientRect()
        const at = link.getBoundingClientRect()
        const width = element.offsetWidth
        const room = document.documentElement.clientWidth
        const left = Math.max(8, Math.min(at.left, room - width - 8))
        let top = at.bottom + 4
        if (at.bottom + element.offsetHeight + 8 > window.innerHeight && at.top - element.offsetHeight - 4 > 0) {
            top = at.top - element.offsetHeight - 4
        }
        element.style.left = (left - box.left - parent.clientLeft + parent.scrollLeft) + 'px'
        element.style.top = (top - box.top - parent.clientTop + parent.scrollTop) + 'px'
    }

    function openPopup(link) {
        let points, text, label, markLarge
        if (link.classList.contains('zone-spawns')) {
            label = link.dataset.name
            points = npcPoints(link.dataset.npc, label)
            if (!points.length) return false
            text = points.length + ' spawn point' + (points.length === 1 ? '' : 's')
            markLarge = () => markNpc(link.dataset.npc, label)
        } else {
            const point = parseLoc(link.dataset.loc)
            if (!point) return false
            points = [point]
            text = '/loc ' + [point.y, point.x, point.z].filter(c => c !== null).join(', ')
            label = locLabel(link)
            markLarge = () => markOnMap(link)
        }
        const zone = (document.querySelector('.zone-title h1') || {}).textContent || 'the zone'
        const element = document.createElement('span')
        element.className = 'zone-locpop'
        element.id = 'zone-locpop'
        element.setAttribute('role', 'group')
        element.setAttribute('aria-label', text + ' on the map of ' + zone)
        element.innerHTML = '<span class="zone-locmap zone-locpop-map"><span class="zone-locpop-wait">Drawing the map…</span></span>' +
            '<span class="zone-locpop-text"><strong></strong><span class="zone-locpop-label"></span></span>' +
            '<span class="zone-locpop-actions"></span>' +
            '<button type="button" class="zone-locpop-close" aria-label="Close">×</button>'
        element.querySelector('strong').textContent = text
        element.querySelector('.zone-locpop-label').textContent = label
        const actions = element.querySelector('.zone-locpop-actions')
        if (window.zoneMap) {
            const big = document.createElement('a')
            big.href = link.getAttribute('href')
            big.textContent = 'Show on the large map'
            big.addEventListener('click', event => {
                if (event.ctrlKey || event.metaKey || event.shiftKey || event.button !== 0) return
                closePopup(false)
                if (markLarge()) event.preventDefault()
            })
            actions.appendChild(big)
        }
        element.querySelector('.zone-locpop-close').addEventListener('click', () => closePopup(true))
        element.addEventListener('focusout', event => {
            if (popup && popup.element === element && event.relatedTarget &&
                !element.contains(event.relatedTarget) && event.relatedTarget !== link) closePopup(false)
        })
        link.after(element)
        link.setAttribute('aria-expanded', 'true')
        link.setAttribute('aria-controls', element.id)
        popup = {element, link}
        placePopup(element, link)

        const drawing = element.querySelector('.zone-locpop-map')
        if (!mapFileUrls().length) {
            drawing.remove()
            placePopup(element, link)
            return true
        }
        loadOutline().then(found => {
            if (!popup || popup.element !== element) return
            drawing.textContent = ''
            if (found) drawing.appendChild(locSvg(found, points))
            else drawing.remove()
            placePopup(element, link)
        })
        return true
    }

    document.addEventListener('click', event => {
        if (popup && !popup.element.contains(event.target) && !popup.link.contains(event.target)) closePopup(false)
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.button !== 0) return
        if (event.target.closest('#marked a')) {
            event.preventDefault()
            clearMarks()
            return
        }
        const link = event.target.closest('a.zone-loc[data-loc], a.zone-spawns[data-npc]')
        if (!link) return
        event.preventDefault()
        if (popup && popup.link === link) {
            closePopup(false)
            return
        }
        closePopup(false)
        if (!openPopup(link)) window.location.href = link.href  // nothing to draw here: the address marks it
    })
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape' && popup) {
            event.preventDefault()  // the map's wide view leaves on Esc only when nothing else used it
            closePopup(true)
        }
    })
    window.addEventListener('resize', () => {
        if (popup) placePopup(popup.element, popup.link)
    })

    // -- print --------------------------------------------------------------------------------------------------
    let closedForPrint = []
    window.addEventListener('beforeprint', () => {
        closedForPrint = Array.from(document.querySelectorAll('details.zone-more:not([open])'))
        closedForPrint.forEach(d => { d.open = true })
    })
    window.addEventListener('afterprint', () => {
        closedForPrint.forEach(d => { d.open = false })
        closedForPrint = []
    })

    document.addEventListener('DOMContentLoaded', () => {
        document.querySelectorAll('.zone-reference').forEach(page => page.classList.add('zone-js'))
        document.querySelectorAll('.zone-reference table.zone-table').forEach(table => {
            setUpSorting(table)
            if (table.dataset.filter) setUpFilter(table)
        })
        document.querySelectorAll('.zone-reference .zone-tabs').forEach(setUpTabs)
        revealHash(true)
        // The tabs hid what was above a row the address names, and images above it may still be loading: once the
        // page has loaded, bring the row into view again (unless the reader has moved on)
        const target = targetOf(window.location.hash)
        if (target && target.closest('.zone-panel')) {
            let moved = false
            const stop = () => { moved = true }
            ;['wheel', 'keydown', 'touchstart', 'mousedown'].forEach(type => window.addEventListener(type, stop, {once: true, passive: true}))
            window.addEventListener('load', () => {
                if (!moved) target.scrollIntoView({behavior: 'instant'})
            }, {once: true})
        }
    })
})()
