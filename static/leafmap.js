// The zone page's interactive map (zones/templates/zones/view_zone.html), drawn with Leaflet from the zone's map
// files (static/assets/maps/<zone>[_1-3].txt, Brewall's format):
//   L x1, y1, z1, x2, y2, z2, r, g, b        a line
//   P x, y, z, r, g, b, size, label          a labelled place
// Map files store x and y negated: a point's /loc is (-y, -x, z), and the map's lat/lng are /loc y and x.
// The Z range slider shows the lines and places within a range of heights.
//
// window.zoneMap.mark(points, {label, fit}) highlights points given in /loc ({y, x, z, label, box}): one point as an
// X, several as dots. The ?loc= / ?npc= addresses and the spawn counts use it (static/js/zone-reference.js, the
// #map-marks data). The map's figure is hidden in the HTML, an empty box without JavaScript, and shown here.
//
// Two buttons at the map's top right change its size, keeping what it shows (centre and zoom): "Wide view" (as
// YouTube's theater mode) spans the page's content column and most of the window's height, pushing the page down,
// and is remembered (localStorage); "Full screen" fills the screen (the Fullscreen API, or a fixed layer over the
// page where there is none), Esc or the same button leaving it.
document.addEventListener('DOMContentLoaded', function () {
    // https://github.com/Leaflet/Leaflet/issues/9067
    const mapContainer = document.getElementById('zone-map')
    const figure = mapContainer.closest('figure')
    figure.hidden = false
    const sizes = setUpSizes(figure, mapContainer)
    const map = L.map(mapContainer, {
        crs: L.CRS.Simple,
        minZoom: -5,
        maxZoom: 5,
        zoomSnap: 0.25,
        attributionControl: false
    });

    L.Util.extend(L.CRS.Simple, {transformation: new L.Transformation(-1, 0, -1, 0)});

    map.setView([0, 0], -1)
    sizes.attach(map)

    const pointsLayer = L.layerGroup().addTo(map)
    const linesLayer = L.layerGroup().addTo(map)
    const marksLayer = L.layerGroup().addTo(map)
    let points = []
    let lines = []
    let zMin = Number.POSITIVE_INFINITY
    let zMax = Number.NEGATIVE_INFINITY
    let loaded = false
    let pendingMark = null
    let marked = []

    // fileNames: URLs of the zone's map files that exist, from the page (see the zone_map_urls filter)
    function loadMap(fileNames) {
        Promise.all(fileNames.map(fileName => loadFile(fileName))).then(() => {
            // A few zones have no map files: there is no height range for the slider, so say so instead
            if (!Number.isFinite(zMin) || !Number.isFinite(zMax)) {
                document.getElementById('z-filter-container').textContent = 'No map data for this zone'
                loaded = true
                return
            }
            // noUiSlider needs min < max; widen a perfectly flat map's range slightly
            if (zMin === zMax) {
                zMin -= 1
                zMax += 1
            }
            initializeSliders()
            updateMapBasedOnZRange()
            fitToMap()
            loaded = true
            if (pendingMark) {
                mark(pendingMark.points, pendingMark.options)
                pendingMark = null
            }
        })
    }

    // Show the whole map, not a fixed corner of it, on load and when the page is printed (the printed map has
    // another size than the screen's); with places marked, show them instead
    function fitToMap() {
        map.invalidateSize()
        if (marked.length) {
            showMarked(true)
            return
        }
        // the zone as the base file draws it: the other files (_1 to _3) can hold a legend far off to one side
        const shown = lines.some(line => line.base) ? lines.filter(line => line.base) : lines
        if (!shown.length) {
            return
        }
        map.fitBounds(L.latLngBounds(shown.flatMap(line => line.points)), { padding: [10, 10], animate: false })
    }

    window.addEventListener('beforeprint', fitToMap)
    window.addEventListener('afterprint', fitToMap)

    function loadFile(fileName) {
        return fetch(fileName)
            .then(response => response.text())
            .then(content => {
                const { lines: fileLines, points: filePoints } =
                    createLinesAndPointsFromContent(content)
                const base = !/_[123](\.[0-9a-f]+)?\.txt$/.test(fileName.split('?')[0])
                fileLines.forEach(line => { line.base = base })
                points.push(...filePoints)
                lines.push(...fileLines)
            })
            .catch(error => {
                console.error(`Error fetching or parsing file ${fileName}:`, error)
            })
    }

    function createLinesAndPointsFromContent(content) {
        const lines = []
        const points = []
        const linesData = content.split('\n')

        linesData.forEach(lineData => {
            const trimmed = lineData.trim()
            const type = trimmed.charAt(0)

            if (type === 'L') {
                const parts = trimmed.slice(1).split(',').map(p => p.trim())
                const x1 = parseFloat(parts[0])
                const y1 = parseFloat(parts[1])
                const z1 = parseFloat(parts[2])
                const x2 = parseFloat(parts[3])
                const y2 = parseFloat(parts[4])
                const z2 = parseFloat(parts[5])
                if ([x1, y1, z1, x2, y2, z2].some(Number.isNaN)) {
                    return
                }

                lines.push({
                    points: [
                        [-y1, -x1],
                        [-y2, -x2]
                    ],
                    z: Math.max(z1, z2),
                    color: rgbToHex(parts[6], parts[7], parts[8])
                })

                zMin = Math.min(zMin, z1, z2)
                zMax = Math.max(zMax, z1, z2)
            } else if (type === 'P') {
                // the label may itself hold commas: it is everything after the seventh
                const parts = trimmed.slice(1).split(',')
                const x = parseFloat(parts[0])
                const y = parseFloat(parts[1])
                const z = parseFloat(parts[2])
                if ([x, y, z].some(Number.isNaN)) {
                    return
                }
                const description = parts.slice(7).join(',').trim().replace(/_/g, ' ').replace(/`/g, "'")

                points.push({
                    y: -y,  // /loc y
                    x: -x,  // /loc x
                    z: z,
                    color: rgbToHex(parts[3], parts[4], parts[5]),
                    description: description
                })

                zMin = Math.min(zMin, z)
                zMax = Math.max(zMax, z)
            }
        })

        return { lines: lines, points: points }
    }

    function initializeSliders() {
        const container = document.getElementById('z-filter-container')

        const zSlider = document.createElement('div')
        zSlider.id = 'slider-square'
        zSlider.className = 'slider-styled'
        container.appendChild(zSlider)

        noUiSlider.create(zSlider, {
            start: [zMin, zMax],
            connect: true,
            range: {
                min: zMin,
                max: zMax
            },
            tooltips: false,
            format: {
                to: function (value) {
                    return value.toFixed(2)
                },
                from: function (value) {
                    return Number(value)
                }
            }
        })
        zSlider.style.width = '100px'
        zSlider.noUiSlider.on('update', updateMapBasedOnZRange)
    }

    const ZFilterControl = L.Control.extend({
        onAdd: function () {
            const container = L.DomUtil.create('div', 'leaflet-bar')
            container.id = 'z-filter-container'

            const label = L.DomUtil.create('label', '', container)
            label.innerHTML = 'Z Range:'

            return container
        }
    })

    map.addControl(new ZFilterControl({ position: 'bottomleft' }))

    function zSlider() {
        const slider = document.getElementById('slider-square')
        return slider && slider.noUiSlider
    }

    function updateMapBasedOnZRange() {
        const slider = zSlider()
        if (!slider) {
            return
        }
        const zRange = slider.get()
        const zLow = parseFloat(zRange[0])
        const zHigh = parseFloat(zRange[1])

        pointsLayer.clearLayers()
        linesLayer.clearLayers()

        // The map files' labelled places, as dots in the file's colour with the label on hover
        points.forEach(point => {
            if (point.z >= zLow && point.z <= zHigh) {
                const marker = L.circleMarker([point.y, point.x], {
                    color: point.color,
                    fillColor: point.color,
                    fillOpacity: 0.8,
                    radius: 4,
                    weight: 1,
                }).addTo(pointsLayer)
                if (point.description) {
                    marker.bindTooltip(point.description + ' (' + Math.round(point.y) + ', ' + Math.round(point.x) +
                        ', ' + Math.round(point.z) + ')')
                }
            }
        })

        lines.forEach(line => {
            if (line.z >= zLow && line.z <= zHigh) {
                L.polyline(line.points, {
                    color: line.color,
                    weight: 1,
                    smoothFactor: 0,
                    lineJoin: 'round'
                }).addTo(linesLayer)
            }
        })
    }

    // -- marking places from the page ---------------------------------------------------------------------------
    function showMarked(animate) {
        if (!marked.length) {
            return
        }
        const latLngs = marked.flatMap(p => p.box ? p.box : [[p.y, p.x]])
        if (latLngs.length === 1) {
            map.setView(latLngs[0], Math.max(map.getZoom(), 0), { animate: animate })
        } else {
            map.fitBounds(L.latLngBounds(latLngs), { padding: [40, 40], maxZoom: 1, animate: animate })
        }
    }

    // points: [{y, x, z, label, box}] in /loc; options: {label, fit}
    function mark(newPoints, options) {
        options = options || {}
        if (!loaded) {
            pendingMark = { points: newPoints, options: options }
            return
        }
        marksLayer.clearLayers()
        marked = newPoints.filter(p => Number.isFinite(p.y) && Number.isFinite(p.x))
        // Widen the height range so every marked place shows, with what is at its height
        const slider = zSlider()
        const heights = marked.map(p => p.z).filter(Number.isFinite)
        if (slider && heights.length) {
            const range = slider.get().map(parseFloat)
            if (Math.min(...heights) < range[0] || Math.max(...heights) > range[1]) {
                slider.set([zMin, zMax])
            }
        }
        marked.forEach(p => {
            const coords = p.y + ', ' + p.x + (Number.isFinite(p.z) ? ', ' + p.z : '')
            const text = p.label ? p.label + ' (' + coords + ')' : '/loc ' + coords
            if (p.box) {
                L.rectangle(p.box, { color: '#d6336c', weight: 2, fillOpacity: 0.15, interactive: false })
                    .addTo(marksLayer)
            }
            if (marked.length === 1) {
                // one place: an X, as the page's small /loc maps draw it
                L.marker([p.y, p.x], {
                    icon: L.divIcon({
                        className: 'zone-mark-x', iconSize: [22, 22], iconAnchor: [11, 11],
                        html: '<svg viewBox="-11 -11 22 22" width="22" height="22" aria-hidden="true">' +
                            '<path d="M-7 -7L7 7M-7 7L7 -7" class="zone-mark-x-halo"/>' +
                            '<path d="M-7 -7L7 7M-7 7L7 -7" class="zone-mark-x-line"/></svg>'
                    }),
                    keyboard: false
                }).addTo(marksLayer).bindTooltip(text.trim(), { permanent: true, direction: 'right', offset: [10, 0] })
                return
            }
            const ring = L.circleMarker([p.y, p.x], {
                color: '#ffffff', weight: 3, radius: 9, fill: false, className: 'zone-mark-halo'
            }).addTo(marksLayer)
            const dot = L.circleMarker([p.y, p.x], {
                color: '#d6336c', weight: 3, radius: 8, fillColor: '#d6336c', fillOpacity: 0.35,
                className: 'zone-mark'
            }).addTo(marksLayer)
            dot.bindTooltip(text.trim(), { permanent: marked.length === 1, direction: 'top', offset: [0, -8] })
            ring.bringToBack()
        })
        showMarked(false)
    }

    window.zoneMap = { mark: mark, clear: () => { marksLayer.clearLayers(); marked = [] } }

    function componentToHex(c) {
        c = typeof c === 'string' ? parseInt(c) : c
        var hex = (Number.isFinite(c) ? c : 0).toString(16)
        return hex.length == 1 ? '0' + hex : hex
    }

    function rgbToHex(r, g, b) {
        return '#' + componentToHex(r) + componentToHex(g) + componentToHex(b)
    }

    loadMap(mapFileUrls)

    // What the page's address asked to mark (?loc= or ?npc=), from the server
    const requested = document.getElementById('map-marks')
    if (requested) {
        const request = JSON.parse(requested.textContent)
        mark(request.points.map(p => Object.assign({ label: request.kind === 'npc' ? request.name : '' }, p)),
            { label: request.label, fit: request.fit })
    }

    // Grid spacing by zoom. Zooms step by a quarter (zoomSnap), so the ranges meet: each integer zoom's spacing
    // covers the zooms that round to it (L.SimpleGraticule keeps the last spacing for a zoom no range covers,
    // which crowded the labels)
    var gratOps = {
        interval: 200,
        showOriginLabel: false,
        redraw: 'move',
        zoomIntervals: [
            { start: -5.5, end: -4.51, interval: 2500 },
            { start: -4.5, end: -3.51, interval: 1000 },
            { start: -3.5, end: -1.51, interval: 500 },
            { start: -1.5, end: 0.49, interval: 200 },
            { start: 0.5, end: 1.49, interval: 100 },
            { start: 1.5, end: 3.49, interval: 50 },
            { start: 3.5, end: 10, interval: 10 }
        ]
    }
    L.simpleGraticule(gratOps).addTo(map)
    var mouseOps = {
        position: 'bottomright',
        emptyString: 'coords',
        separator: ', ',
        latFormatter: function (num) {
            var formatted = 'Y: ' + L.Util.formatNum(num, 1)
            return formatted
        },
        lngFormatter: function (num) {
            var formatted = 'X: ' + L.Util.formatNum(num, 1)
            return formatted
        }
    }
    L.control.mousePosition(mouseOps).addTo(map)
})

// -- the map's size: wide view and full screen ------------------------------------------------------------------
const WIDE_KEY = 'zoneMapWide'
const ICONS = {
    // a wide frame (theater mode), and a narrower one to go back
    wide: '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="2.5" y="6" width="19" height="12" rx="1.5"/><path d="M6 12h12M8.5 9.5 6 12l2.5 2.5M15.5 9.5 18 12l-2.5 2.5"/></svg>',
    narrow: '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="5.5" y="7" width="13" height="10" rx="1.5"/><path d="M2 12h3M19 12h3"/></svg>',
    // corners pointing out, and in
    full: '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/></svg>',
    exit: '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M9 4v5H4M20 9h-5V4M15 20v-5h5M4 15h5v5"/></svg>'
}

function readWide() {
    try {
        return window.localStorage.getItem(WIDE_KEY) === '1'
    } catch (e) {
        return false
    }
}

function saveWide(on) {
    try {
        if (on) window.localStorage.setItem(WIDE_KEY, '1')
        else window.localStorage.removeItem(WIDE_KEY)
    } catch (e) { /* private browsing: not remembered */ }
}

// figure: the map's <figure>; element: the Leaflet container. Returns {attach(map)}, called once the map exists.
function setUpSizes(figure, element) {
    const page = document.documentElement
    const nativeFull = !!(element.requestFullscreen && document.fullscreenEnabled !== false)
    let map = null
    let wide = readWide()
    let overlay = false  // the fallback full screen, without the Fullscreen API
    let wideButton = null
    let fullButton = null

    function isFull() {
        return overlay || document.fullscreenElement === element
    }

    // Wide view spans the content column (.main-content), wider than the page's text column on a large screen
    function placeWide() {
        figure.style.marginLeft = ''
        figure.style.width = ''
        if (!wide) return
        const column = figure.closest('.main-content')
        const parent = figure.parentElement
        if (!column || !parent) return
        const style = getComputedStyle(column)
        const left = column.getBoundingClientRect().left + column.clientLeft + parseFloat(style.paddingLeft)
        const width = column.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight)
        const offset = parent.getBoundingClientRect().left - left
        if (offset > 0.5 || width > parent.clientWidth + 0.5) {
            figure.style.marginLeft = (-offset) + 'px'
            figure.style.width = width + 'px'
        }
    }

    // After a change of size: the same centre and zoom, at the new size
    function keepView() {
        if (!map) return
        const size = map.getSize()  // Leaflet's size before the change, until invalidateSize
        if (size.x === element.clientWidth && size.y === element.clientHeight) return
        const centre = map.getCenter()
        const zoom = map.getZoom()
        map.invalidateSize({ pan: false, animate: false })
        map.setView(centre, zoom, { animate: false })
    }

    function show() {
        figure.classList.toggle('zone-map-wide', wide)
        element.classList.toggle('zone-map-overlay', overlay)
        page.classList.toggle('zone-map-overlay-on', overlay)
        placeWide()
        if (wideButton) {
            const label = wide ? 'Default view' : 'Wide view'
            wideButton.setAttribute('aria-pressed', wide ? 'true' : 'false')
            wideButton.setAttribute('aria-label', label)
            wideButton.title = label
            wideButton.innerHTML = wide ? ICONS.narrow : ICONS.wide
            wideButton.hidden = isFull()
        }
        if (fullButton) {
            const full = isFull()
            const label = full ? 'Exit full screen' : 'Full screen'
            fullButton.setAttribute('aria-label', label)
            fullButton.title = full ? label + ' (Esc)' : label
            fullButton.innerHTML = full ? ICONS.exit + '<span class="zone-map-size-text">Exit full screen</span>'
                : ICONS.full
            fullButton.classList.toggle('zone-map-size-labelled', full)
        }
        keepView()
    }

    function setWide(on) {
        wide = on
        saveWide(on)
        show()
        // bring the whole map into view, just under the navbar
        const navbar = parseFloat(getComputedStyle(page).getPropertyValue('--navbar-height')) || 84
        const top = element.getBoundingClientRect().top
        if (on && Math.abs(top - navbar - 8) > 1) {
            window.scrollBy({ top: top - navbar - 8, behavior: 'instant' })
        }
    }

    function setFull(on) {
        if (on === isFull()) return
        if (nativeFull) {
            if (on) {
                element.requestFullscreen().catch(() => {  // refused (an iframe without permission...): the layer
                    overlay = true
                    show()
                })
            } else if (document.fullscreenElement === element) {
                document.exitFullscreen()
            } else {
                overlay = false
                show()
            }
            return
        }
        overlay = on
        show()
    }

    document.addEventListener('fullscreenchange', () => {
        show()
        if (fullButton && document.fullscreenElement === element) fullButton.focus()
    })
    document.addEventListener('keydown', event => {
        if (event.key !== 'Escape') return
        if (overlay) {
            setFull(false)
            if (fullButton) fullButton.focus()
            return
        }
        // Esc also leaves wide view, unless it closed a /loc popup, cleared a filter box or the map is full screen
        const target = event.target
        const typing = target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable)
        if (wide && !isFull() && !event.defaultPrevented && !typing && !document.querySelector('.zone-locpop')) {
            setWide(false)
            if (wideButton) wideButton.focus()
        }
    })
    window.addEventListener('resize', placeWide)
    // the sidebar folding, the window or the page's column changing: the map's width follows, its view kept
    if (window.ResizeObserver) {
        const column = figure.closest('.main-content')
        new ResizeObserver(() => {
            placeWide()
            keepView()
        }).observe(column || element)
        new ResizeObserver(keepView).observe(element)
    }
    // the printed map: its page size, not the screen's
    window.addEventListener('beforeprint', () => {
        figure.style.marginLeft = ''
        figure.style.width = ''
    })
    window.addEventListener('afterprint', placeWide)

    show()  // the remembered wide view, before Leaflet reads the map's size

    function button(className, onClick) {
        const b = L.DomUtil.create('button', 'zone-map-size ' + className)
        b.type = 'button'
        L.DomEvent.on(b, 'click', event => {
            L.DomEvent.stop(event)
            onClick()
        })
        return b
    }

    const SizeControl = L.Control.extend({
        onAdd: function () {
            const bar = L.DomUtil.create('div', 'leaflet-bar zone-map-sizes')
            bar.setAttribute('role', 'group')
            bar.setAttribute('aria-label', 'Map size')
            wideButton = button('zone-map-wide-button', () => setWide(!wide))
            fullButton = button('zone-map-full-button', () => setFull(!isFull()))
            bar.append(wideButton, fullButton)
            L.DomEvent.disableClickPropagation(bar)
            L.DomEvent.disableScrollPropagation(bar)
            return bar
        }
    })

    return {
        attach(leafletMap) {
            map = leafletMap
            map.addControl(new SizeControl({ position: 'topright' }))
            show()
        }
    }
}
