> Appendix to the round 1 report, [docs/design-review/round-1.md](round-1.md). This is the specialist's report as written on December 30, 2026, against commit f47f22d1 on a development copy of the database. It was written before bugs B1–B31 were fixed, so file and line references describe the code as it was then. Screenshots it mentions were working files and are not kept.

# Frontend engineering review: patch archive (FE-)

Reviewer role: frontend engineering (responsive behaviour, component architecture, interaction states, implementation
quality, feasibility and cost, performance). Measured against the review server http://127.0.0.2:8765 (DEBUG on, Django
runserver, no HTML compression, dev copy of the data: 978 messages). Browser checks used headless Firefox 162, both
viewport screenshots and a small WebDriver BiDi script that scrolls, presses keys and reads layout values. Screenshots I
took are in `(review scratch folder)/shots/fe-*`. My scripts are in
`(review scratch folder)/fe/`.

## Summary

The patch app is built in two generations. The newer pages (year, topic and source listings, coverage, trends, compare,
correction) are rendered on the server, small (35-213 KB raw), work without JavaScript, and use links with
`aria-current` for their toggles. Those are the right base for an archive. The two pages visitors use most, `/patch/`
and the message page, are older code. Each has a large inline `<style>` block (14 KB with 115 `!important` on the index;
18 KB with 93 on the message page) that overrides global Bootstrap classes and leaks into the site chrome. Their layout
depends on JavaScript.

The biggest engineering problem is `/patch/`. It is 2.3 MB of HTML and 11,002 elements, because it renders all 933
messages three times. Without JavaScript it shows every message twice, and on a phone its sticky year bar covers more
than half the screen. Four objective defects are cheap to fix:
- a search made only of `-word` exclusions shows message text as raw HTML, so `<msg>` disappears from the preview;
- the arrow-key handler on the message page goes to another message when you press Left or Right on a line number, or
  Alt+Left;
- the listing tables make the whole page scroll sideways at 390 px and below;
- the sticky month sidebar on the message page slides over the navbar.

The CSP does not block any likely fix: it already allows `'unsafe-inline'` and `'self'`. The real limits are the
global `main.css` rules (`.card a {… !important}`, `p {font-size:16px}`), which every patch template has to fight.

Measurements (raw bytes, without compression; gzip and brotli were computed locally on the same HTML):

| Page | Raw | gzip -6 | brotli -5 | Elements | Links | Server time |
|---|---|---|---|---|---|---|
| `/patch/` | 2,315,775 | 109,133 | 75,053 | 11,002 | 2,951 | 0.37 s |
| `/patch/?scope=all` | 2,431,796 | – | – | 11,634 | 3,086 | 0.39 s |
| `/patch/?q=the` (search, no paging) | 2,402,421 | – | – | – | – | 0.26 s |
| `/patch/?tag=spells` | 1,152,182 | – | – | 5,580 | 1,472 | 0.24 s |
| `/patch/tag/spells/` (same messages, fixed address) | 212,860 | 17,120 | 13,760 | 4,017 | 881 | 0.13 s |
| `/patch/view/1999-10-28-1` | 161,067 | 22,302 | 20,108 | 844 | 223 | 0.05 s |
| `/patch/view/2016-08-17-1` (long) | 186,774 | 34,727 | 26,897 | 1,104 | 326 | 0.08 s |
| `/patch/year/1999/` | 70,704 | 10,119 | 8,841 | 995 | 233 | 0.03 s |
| `/patch/coverage/` | 129,846 | 17,182 | 14,718 | 1,549 | 509 | 0.14 s |
| `/patch/export/json/` | 7,346,585 | – | – | – | – | 0.89 s |

- **Whitespace:** 1,515,440 of the 2.3 MB on `/patch/` (65 %) is template indentation.
- **Requests:** every patch page makes 13 requests. Four of them are blocking stylesheets (Bootstrap from jsDelivr, Font
  Awesome from use.fontawesome.com, main.css, search.css). Seven are scripts at the end of the body, and two are icons.
- **Timing:** loaded locally, `/patch/` reached first contentful paint at 479 ms and domInteractive at 511 ms. The long
  message page reached domInteractive at 139 ms.

## Findings, ordered by severity

### FE-1: `/patch/` renders the whole archive three times on one 2.3 MB page, and loads every message body to do it
- **Location:** `patch/templates/patch/index.html` lines 758-833 (`#browse-cards` with `.grid-only` and
  `.compact-only`, and `#browse-expansions`); `patch/views.py` `index()` (around lines 300-345); search branch lines
  586-649.
- **Evidence:**
  - Each of the 933 messages appears in a card, again in a compact item, and again in the expansion view. That is
    2,951 links and 11,002 elements. The card block alone is 1.65 MB, the expansion block 591 KB.
  - The view fetches `body_plaintext` for every message (`patches_qs.values(..., 'body_plaintext', ...)`) only to run
    `truncatewords:15` on it. It runs two more querysets on the same filter. Server time is 0.37 s, against 0.03-0.13 s
    for the listing pages.
  - Search has the same pattern: results are rendered as cards and again as a hidden list, with no paging.
    `/patch/?q=the` is 2.4 MB.
  - `/patch/?tag=spells` is 1.15 MB while `/patch/tag/spells/`, which lists the same messages at a fixed address, is
    213 KB.
- **User impact:**
  - On a phone, the browser has to parse and lay out 11 k elements, with hover transitions on 978 cards
    (`transition: all`), before the page responds.
  - Saving a page means saving 2.3 MB, and archive crawlers store three copies of every link.
  - If production does not compress HTML, it's a 2.3 MB download. Even compressed it is 75-109 KB, against 9-17 KB for
    a listing page.
- **Severity:** High
- **Recommendation:** make `/patch/` a hub: the search form, the filters, the newest 20-50 messages, and the "Browse the
  whole archive" year, topic and source links, which already exist.
  - Render one view only. Pick it with links that carry a query parameter (for example `?view=compact`), styled like
    the trends page's `.trend-measure` links with `aria-current`. They then work without JavaScript, and each view gets
    an address.
  - Keep an `id="year-YYYY"` element for every year (each a short block linking to `/patch/year/YYYY/`). Old fragment
    links such as `/patch/#year-2010` can't be redirected on the server, but they still land on the right year.
  - Page search results (or cap them with a "show all" link), and render one result list only.
  - Wrap the loops in `{% spaceless %}` or reduce the indentation. That saves about 65 % of the raw bytes on any list
    that stays long.
  - Get previews from the database (`Substr` or a stored summary field) rather than loading whole bodies.
  - **Cost:** low to medium. It touches the template and view only, and needs no CSP change.
- **Confidence:** High
- **Kind:** Defect (performance), Opportunity

### FE-2: Without JavaScript, `/patch/` lists every message twice
- **Location:** `index.html` lines 437-439 (`.view-grid .compact-only {display:none}`), line 948 (the `view-grid`
  class is added only by `DOMContentLoaded`).
- **Evidence:** in the screenshot with JavaScript disabled, `shots/fe-nojs-index-1440.png`, the 2026 cards are followed
  by the same 23 messages again as compact items, then 2025, and so on. The Cards / Compact / Expansions buttons are
  shown but do nothing.
- **User impact:** text browsers, reader modes, some archive replays and anyone with scripts blocked get a duplicated
  list of 1,866 entries. The owner specifically values pages that work without JavaScript.
- **Severity:** High
- **Recommendation:** fixing FE-1 removes this. As a quick fix, put `view-grid` in the server-rendered `class`
  attribute and hide the view buttons until the script runs (the `hidden` pattern that `listing.html` already uses for
  "Hide context").
- **Confidence:** High
- **Kind:** Defect

### FE-3: On a phone, the sticky year bar covers more than half the screen and hides the year headings
- **Location:** `index.html` `.year-nav-sticky` (lines 233-243, sticky at `top: 80px`, `z-index: 100`, mobile
  `top: 60px`); `.year-group-header` (sticky at `top: 140px` / `100px`, `z-index: 99`); `.year-group`
  `scroll-margin-top: 120px`; the year-link script (lines 952-963).
- **Evidence:**
  - Measured box heights: 446 px at 390 wide and 152 px at 1440 wide. Scrolled at 390x844
    (`shots/fe-bidi-index-scrolled-390.png`), the bar holds 29 year buttons in 10 rows and covers y = 60-506, which is
    53 % of the viewport.
  - Year headings stick at 100 px or 140 px, under a bar that ends at 232 px (desktop) or 506 px (phone), and they
    have the lower z-index, so they never show. On desktop, the 2025 heading is missing in
    `shots/fe-bidi-index-scrolled-1440.png`.
  - Clicking a year scrolls the heading to 120 px, under the bar. The click handler calls `preventDefault()`, so the
    address never gets `#year-…`: the position can't be shared, and Back doesn't return to it.
  - The bar's `top: 80px` overlaps the 84 px navbar by 4 px. Its negative margin makes it wider than the card content
    (x = 74 against 90).
  - `updateActiveYear` runs on every scroll event, without throttling, and reads `getBoundingClientRect` on 29
    sections.
- **User impact:** on mobile, the list scrolls through a strip of about 340 px. The reader loses track of which year
  they are in, and the jump links land the target out of sight.
- **Severity:** High
- **Recommendation:**
  - Don't make a 29-item wrapping bar sticky. Keep it static at the top, or turn it into one horizontally scrolling row
    (`overflow-x: auto; flex-wrap: nowrap`), or use a `<select>` on narrow screens.
  - Base the sticky offsets on `var(--navbar-height)`, and set `scroll-margin-top` from the real stuck height.
  - Drop the `preventDefault` and use `scroll-behavior: smooth` in CSS so the hash still updates.
  - Replace the scroll handler with an `IntersectionObserver`.
  - **Cost:** low (CSS and about 20 lines of JavaScript). FE-1's hub design largely removes the need for the bar.
- **Confidence:** High
- **Kind:** Defect

### FE-4: A search made only of exclusions shows message text as raw HTML
- **Location:** `patch/views.py` `highlight_text()` lines 35-38 (`if not text or highlighter is None: return text`);
  `index.html` lines 594, 605, 627 and 639 (`title_highlighted|safe` and `content_preview|safe`).
- **Evidence:**
  - A query with no positive terms has no highlight patterns. For example `-zzzzqq`, which the help text invites
    ("`-word` leaves out messages with that word"). `highlight_text` then returns the text unescaped, and the template
    marks it safe.
  - `/patch/?q=-zzzzqq&start_date=1998-07-01&end_date=1998-09-30` emits, verbatim, `use the /petition <msg> command`.
    The browser parses `<msg>` as an element, so the preview reads "use the /petition  command".
  - On this dev copy, 10 messages contain `<word>` text, for example `/split <plat> <gold> <silver> <copper>` and
    `/say hello <npc's name>`.
- **User impact:**
  - The previews silently change a message's original text, which breaks the owner's hard rule.
  - Message text and titles are treated as trusted HTML. The CSP allows `'unsafe-inline'` scripts, so an imported text
    containing markup would run.
- **Severity:** Medium (the exposure is narrow: exclusion-only queries, previews only)
- **Recommendation:** return `escape(text)` (or `conditional_escape`) in the early-return branch. Add a test with an
  exclusion-only query over a message containing `<x>`.
  - **Cost:** one line.
- **Confidence:** High
- **Kind:** Defect

### FE-5: The arrow-key handler on the message page goes to another message from inside the page's own widgets and on Alt+Left
- **Location:** `view_patch_message.html` lines 769-777.
- **Evidence:**
  - The handler skips only `INPUT` and `TEXTAREA` targets, and it doesn't check modifier keys.
  - Measured in the browser:
    - Focus line number 1 in Plain Text and press ArrowRight: the page goes to `/patch/view/1999-10-29-1`. The
      line-number widget handles Up, Down, PageUp, PageDown, Home and End itself (lines 903-913), so Left and Right
      fall through.
    - Press Alt+ArrowLeft, the browser's Back shortcut: the page goes to the previous message, `1999-10-21-1`.
  - From the code, the same happens with Shift+Arrow (extending a text selection), inside a `<select>` (the "Credited
    to…" pattern), with `<summary>` focused, and in the correction form's radio buttons for Left and Right.
  - The Bootstrap tab list is not affected: Bootstrap stops propagation there (checked).
- **User impact:**
  - A keyboard user working with the line links the page advertises loses their place.
  - Alt+Left goes to another message instead of back in history, so users can't return to the page they came from.
- **Severity:** Medium
- **Recommendation:**
  - Return early when `e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || e.defaultPrevented`, and when the target is
    inside `input, textarea, select, [contenteditable], summary, .pl-lines, [role=tab]`.
  - Or drop the shortcut: the Previous and Next links are already at the top. If it stays, put `rel="prev"` and
    `rel="next"` on those links.
  - **Cost:** a few lines.
- **Confidence:** High
- **Kind:** Defect

### FE-6: Listing tables make the whole page scroll sideways at 390 px and below
- **Location:** `patch/templates/patch/includes/listing_table.html` and `listing_style.html` (no scroll wrapper, no
  narrow-screen rule). Used by `/patch/year/<y>/`, `/patch/tag/<t>/` and `/patch/source/<key>/`. The table on
  `topics.html` has the same problem.
- **Evidence:**
  - `document.documentElement.scrollWidth`:
    - 523 on `/patch/year/1999/` at both 320 and 390;
    - 524 on `/patch/tag/spells/` at 390;
    - 384 on `/patch/topics/` at 320;
    - 375 on `/patch/` at 320 (the "Credited to…" select runs to x = 375).
  - The Source column is cut off at the card edge (`shots/year-1999-390.png`, `shots/source-eqtrade-390.png`,
    `shots/fe-year1999-320.png`).
  - `coverage.html` and `trends.html` already wrap their wide content in `overflow-x: auto` containers, so the fix is
    inconsistently applied.
- **User impact:** the fixed-address listing pages are the core way to browse without JavaScript and the pages
  crawlers reach. On phones the whole page pans sideways, and the Type and Source columns are out of view.
- **Severity:** Medium
- **Recommendation:**
  - Below 576 px, stack the row: show the title first, then a muted second line with date, type and source.
    `display: block` on the cells with CSS is enough, and the markup stays a table. Or wrap the table in the existing
    `.table-scroll` pattern.
  - Give `#source-pick` `max-width: 100%`.
  - **Cost:** low, CSS only.
- **Confidence:** High
- **Kind:** Defect

### FE-7: The message page's sticky month sidebar slides over the navbar
- **Location:** `view_patch_message.html` line 729 (`<div class="sticky-top" style="top: 1rem;">`) and lines 731-732
  (`max-height: calc(100vh - 8rem)`); `main.css` `.navbar` (`position: sticky; z-index: 1000`, height 84 px).
- **Evidence:** measured after scrolling at 1440x900: the navbar is at top 0 with z-index 1000. The sidebar is at top 16
  with z-index 1020 (Bootstrap `.sticky-top`). In `shots/fe-bidi-msg-scrolled-1440.png`, "Patch history in 2016"
  and the January row are drawn over the navbar, next to the Search and Login buttons. The page-level `nav { z-index:
  1025 }` (line 347) loses to `.navbar`'s class selector, so it doesn't help.
- **User impact:** at 992 px and wider, any scroll makes the sidebar collide with the site navigation, and part of the
  navbar can't be clicked.
- **Severity:** Medium
- **Recommendation:**
  - Use `top: calc(var(--navbar-height, 84px) + 1rem)` with a z-index below the navbar, and
    `max-height: calc(100vh - var(--navbar-height, 84px) - 2rem)`.
  - Remove the global `nav {}` rule.
  - **Cost:** trivial.
- **Confidence:** High
- **Kind:** Defect

### FE-8: The page CSS overrides Bootstrap and leaks into the site chrome; the same components are built several times
- **Location:** inline `<style>` in `index.html` (lines 11-480) and `view_patch_message.html` (lines 16-406). The
  `.X-page` blocks in `listing_style.html`, `coverage.html`, `trends.html`, `topics.html`, `compare.html` and
  `correction.html`. Global rules in `static/css/main.css` (`.card a {color:#d4b866 !important}`, `.card p`,
  `p {font-size:16px}`, `.text-muted` defined three times).
- **Evidence:**
  - **Global overrides, scoped to nothing:** `index.html` restyles `.card`, `.btn-primary`, `.form-control`,
    `.text-muted` (to `#999` with `!important`), `.text-decoration-none` and `mark`, plus an attribute hack,
    `span[style*="background"]`. The message page restyles `nav`, `time`, `.card-body`, `.list-group-item`,
    `.accordion-*` and `.col-xl-3 h5`.
  - **Leakage into the chrome:** the footer links (`nav-link text-muted`) are `#999` on `/patch/` but `#ccc` on every
    other page, and the search modal's input gets the index's form overrides.
  - **Fighting main.css:** comments in the templates record the specificity work, for example
    `.pl-lines .pl-num /* .pl-lines outranks main.css's .card a */` and
    `/* main.css sets every p to 16px */`, which is repeated three times.
  - **Duplicated components:**
    - the same three or four "page card" rules appear six times (`.X-page .card`, `h1, h2`, `p, li`);
    - four segmented controls: `.view-selector`, `.trend-measure`, `.compare-options`, `.tag-filter-btn`;
    - two tables: `.listing-table`, `.data-table`;
    - two copy buttons: `.cite-copy`, `.pl-copy`;
    - copy and check SVGs inlined twice per message page.
  - **Not cached:** the CSS is sent with every page. A reader stepping through 20 messages downloads the message
    page's 18 KB block 20 times.
- **User impact:**
  - Users see inconsistencies, such as different link and footer colours between patch pages, and the index's gradient
    cards against the listings' flat tables.
  - The cost of any redesign recommended by this panel goes up, because every visual change has to win against
    `!important` in up to 14 places.
- **Severity:** Medium
- **Recommendation:** create `static/css/patch.css`, loaded from `patch/base.html`'s `extra_css`.
  - Put in it: page shell, card, headings, segmented control (the link-based `aria-current` version), data table,
    badge set, copy button.
  - Scope every rule under a body class (`{% block body_class %}patch-app{% endblock %}`) so nothing leaks into the
    navbar or footer.
  - Delete the global overrides from the templates.
  - Leave page-specific CSS (trend chart, compare diff, coverage grid) in place or move it to the same file.
  - The manifest storage already hashes static files, so long cache lifetimes are safe.
  - **Cost:** medium (about a day), but it lowers the cost of every later visual recommendation.
- **Confidence:** High
- **Kind:** Opportunity (implementation quality)

### FE-9: Every patch page loads third-party code it doesn't use, and Bootstrap Icons markup has no stylesheet
- **Location:** `templates/base.html` lines 32-35 and 82-104; `bi bi-*` markup at `index.html` lines 670-682 and
  `view_patch_message.html` lines 421-436 and 585.
- **Evidence:** sizes are as fetched, compressed.
  - **jQuery 3.7.1:** 30 KB. `base.js`, `search.js` and the patch templates contain no `$(`. It is used only by
    other apps.
  - **Popper:** 6.6 KB, loaded separately although `bootstrap.bundle.min.js` (21 KB) already contains it. The separate
    copy exists for Tippy.
  - **Tippy:** 7.7 KB, plus `item-tooltips.js`. Patch pages have no `.tooltip-link`.
  - **Font Awesome 5.7.0** (from 2019): 11.8 KB of CSS plus a 74 KB `fa-solid-900.woff2`, for about three navbar
    icons.
  - **Bootstrap Icons:** classes are used in 10 places (Previous and Next chevrons, Index house, download, RSS,
    calendar), but no Bootstrap Icons stylesheet is loaded anywhere. Those icons render as nothing (visible in every
    screenshot), and `.bi {color: inherit !important}` is dead code.
  - **Menuetto heading font:** served as a 48 KB TTF, not WOFF2.
  - **Render-blocking CSS from third parties:** two of the four blocking stylesheets come from other origins (jsDelivr
    and use.fontawesome.com), with no `preconnect`.
- **User impact:**
  - Phones download and parse 50-60 KB of unused JavaScript.
  - First paint waits on DNS and TLS to two extra origins.
  - For a long-lived archive, the page's look depends on three CDNs staying up and on replays fetching them.
- **Severity:** Medium
- **Recommendation:**
  - Move jQuery, Popper and Tippy into the `extra_js` of the apps that need them (or into a `{% block vendor_js %}`
    that patch pages leave empty).
  - Self-host Bootstrap. The CSP already allows `'self'`, and whitenoise with hashed names gives long caching.
  - Replace Font Awesome with inline SVG, as the copy buttons already do, and delete the `bi` markup or replace it with
    SVG.
  - Convert Menuetto to WOFF2.
  - **Cost:** low to medium. Changes to `base.html` affect other apps, so check each app's dependency first.
- **Confidence:** High
- **Kind:** Opportunity

### FE-10: Archive pages can't be cached: every anonymous response sets a CSRF cookie, and HTML has no validators
- **Location:** `templates/base.html` line 7 (`<meta name="csrf-token" content="{{ csrf_token }}">`); `MIDDLEWARE` in
  `settings.py` (no `ConditionalGetMiddleware`, no `GZipMiddleware`).
- **Evidence:**
  - Every page response (`/patch/`, `/patch/view/…`) has `Set-Cookie: csrftoken=…` and `Vary: Cookie`, but no
    `Cache-Control`, `ETag` or `Last-Modified`.
  - The meta tag is read only by `search.js` `getCSRFToken()`, and the site search request is a GET
    (`fetch('/common/api/search/?q=…', {method: 'GET'})`), which needs no token.
  - On the review server, HTML is not compressed. Whitenoise compresses only static files.
- **User impact:**
  - A CDN or shared cache in front of the site (the CSP's Cloudflare entries suggest one) won't cache responses that
    carry Set-Cookie, so every visit re-renders the 0.37 s `/patch/`.
  - Browsers can't revalidate. A returning reader downloads the page again in full: 2.3 MB if production doesn't
    compress HTML.
- **Severity:** Medium
- **Recommendation:**
  - Print the CSRF meta only on pages with forms that post through JavaScript (DKP, magelo), or only for logged-in
    users.
  - Add `ConditionalGetMiddleware` (ETag and Last-Modified for free).
  - Consider `cache_control(public, max-age=…)` for anonymous patch pages.
  - Check that production compresses HTML: `curl -sI -H 'Accept-Encoding: br, gzip' <SITE_URL>/patch/ | grep -i
    content-encoding`. If it doesn't, `GZipMiddleware` or the proxy should.
  - **Cost:** low.
- **Confidence:** Medium (production proxy behaviour not observed)
- **Kind:** Opportunity (performance)

### FE-11: Without JavaScript, the site chrome has no route to the patch index on narrow screens
- **Location:** `templates/includes/navbar.html` lines 7-26 (`navbar-brand … d-none d-lg-flex`, Bootstrap collapse
  toggler) and 312-316 (the search button is a JavaScript modal trigger).
- **Evidence:**
  - Below 992 px, the logo and home link are hidden (`shots/*-390.png`, `*-768.png`, `fe-*-320.png`: only the
    hamburger, the search button and Login show).
  - The hamburger needs Bootstrap's JavaScript to open, and "Database" is `href="#"`.
  - The search icon is a `<button>` that opens a JavaScript modal.
  - With scripts off on a phone, a visitor who lands on a message page can reach `/patch/` only through the page's own
    "Index" link, and other pages have only their "← Patch History" link.
- **User impact:** archive replays, text browsers and visitors with scripts blocked can't move around the site from the
  header. On phones there is also no site identity at all.
- **Severity:** Medium
- **Recommendation:**
  - Show a compact brand link at every width.
  - Make the search control an `<a href="/patch/">` (or a site-search page) that JavaScript upgrades to the modal.
  - Consider a `<noscript>` or CSS-only (`:target` or `<details>`) fallback for the collapsed menu, or show "Patch
    History" outside the collapse, since it is the scoped app.
  - **Cost:** low.
- **Confidence:** High
- **Kind:** Defect

### FE-12: The home page's year chart links into the 2.3 MB index instead of the 70 KB year pages
- **Location:** `accounts/templates/accounts/index.html` line 91 (`href="{% url 'patch:index' %}#year-{{ year.patch_year
  }}"`).
- **Evidence:** each bar loads `/patch/` (2.3 MB, 0.37 s on the server), then jumps to a year heading that FE-3's
  sticky bar covers. `/patch/year/<y>/` is the fixed-address page made for this: 70 KB for 1999, tabular, works without
  JavaScript.
- **User impact:** the most visible way in from the home page leads to the slowest and least usable page.
- **Severity:** Medium
- **Recommendation:** link the bars to `{% url 'patch:year' year=… %}`.
  - **Cost:** one line.
- **Confidence:** High
- **Kind:** UX problem

### FE-13: At 320 px, nested padding leaves the message text 186 px wide
- **Location:** `main.css` `.main-content {padding: 16px}` (mobile), `.container-fluid` padding (`view_patch_message.html`
  line 321), card border and `.card-body` padding, `pre.p-3`, and the line-number gutter (`--pl-gutter`).
- **Evidence:** measured at 320: the `#patch-lines` box is 220 px wide and its content 186 px (58 % of the viewport).
  Monospace lines wrap at about 17 characters (`shots/fe-message-320-320.png`: "October 28th," / "7:00am"; the 30-dash
  rules wrap). At 390 the compare page breaks original lines mid-phrase ("March" / "28th") for the same reason
  (`shots/compare-390.png`).
- **User impact:** the archive's main content is hard to read on small phones, and the line structure that line links
  depend on becomes hard to follow.
- **Severity:** Medium
- **Recommendation:**
  - Below 576 px:
    - set `.main-content`, `.container-fluid` and `.card-body` to about 8 px or less horizontally;
    - drop the card border, or put the `pre` flush to the card edge;
    - shrink the gutter (`left: 0.25rem`, narrower `--pl-gutter`);
    - consider 0.8rem type for the `pre`.
  - That gives roughly 260-280 px of text.
  - **Cost:** low, CSS only.
- **Confidence:** High
- **Kind:** UX problem

### FE-14: The global submit handler labels the Search button "Saving…" and disables it
- **Location:** `templates/base.html` lines 191-202; affects the `/patch/` search form, the trends form, and the
  correction form ("Send report").
- **Evidence:** measured: after submitting the `/patch/` search, the button text is "Saving…" and `disabled = true`.
  No patch template sets `data-saving-label` or `data-no-loading`.
- **User impact:** the label is wrong for a search. On a slow search such as `q=the` (2.4 MB), the user sees "Saving…"
  and may think they changed something.
- **Severity:** Low
- **Recommendation:**
  - Apply the handler only to `form[method=post]`, or default the label to "Working…".
  - Set `data-saving-label="Searching…"` on the search forms and "Sending…" on the correction form.
  - **Cost:** trivial.
- **Confidence:** High
- **Kind:** Defect

### FE-15: The progress bar gets stuck after the CSV, JSON and feed buttons
- **Location:** `templates/base.html` lines 148-161. The skip rule checks `link.hasAttribute('download') ||
  href.indexOf('_export=')`. Patch exports are `/patch/export/csv/…` and `/patch/export/json/…`, served
  `Content-Disposition: attachment`, without a `download` attribute (`index.html` lines 565-566 and 669-674).
- **Evidence:** I clicked "CSV" on the search results with navigation blocked, which is what an attachment download
  does to the page. Three seconds later `#page-progress` was at opacity 1 and width "92%", crawling (8 s linear) and
  never completing.
- **User impact:** after a download, a blue bar stays across the top of the page, which suggests the page is still
  loading. The blue (`#8aa3ff`) is also outside the gold palette.
- **Severity:** Low
- **Recommendation:** add `download` to the export links, or skip `/export/` and `/feed/` URLs in the handler.
  - **Cost:** trivial.
- **Confidence:** Medium (a real download may move window focus in some browsers, and the focus handler would then
  clear the bar)
- **Kind:** Defect

### FE-16: Empty and error states are thin or misleading
- **Location:** `index.html` lines 613-616 and 646-648; `patch/views.py` `index()`.
- **Evidence:**
  - **No results:** a zero-result search puts "No patches found matching your criteria." in the first 300 px column of
    the CSS grid, italic, off-centre, with the Cards / List toggle still shown (`shots/fe-search-empty-1440.png`). It
    offers no next step (drop the dates, try the other collection, use Trends).
  - **Reversed dates:** `?start_date=2005-01-01&end_date=2001-01-01` returns 0 results without saying the range is
    reversed.
  - **Invalid date:** `?start_date=2001-13-45` is dropped silently.
  - **Unknown topic:** `?tag=nonexistent` returns 200 with "0 patch history messages, 0 years", no topic marked active
    (not even "All"), and an empty bordered sticky bar (`shots/fe-tag-bogus-1440.png`).
- **User impact:** researchers can't tell "the archive has nothing" from "my query was malformed", which matters for
  questions like "when did X change".
- **Severity:** Low
- **Recommendation:**
  - Render the empty state outside the grid, with the active filters listed and one-click ways to widen each.
  - Validate the dates and say so on the page (swap a reversed range, or report it).
  - Answer 404, or show a "no topic called …" notice, for unknown `tag` values.
  - Hide the view toggle when there are no results.
  - **Cost:** low.
- **Confidence:** High
- **Kind:** UX problem

### FE-17: The CSP doesn't limit the fixes; the inline-everything pattern prevents tightening it later
- **Location:** `settings.py` lines 287-336; inline `onclick=` and `onchange=` in `index.html` (lines 577-580, 689-697
  and 728); inline `<script>` in every patch template.
- **Evidence:**
  - `script-src` and `style-src` already include `'unsafe-inline'`.
  - `script-src` allows seven CDN hosts. Patch pages use only jsDelivr and code.jquery.com; unpkg,
    cdn.datatables.net, ajax.googleapis.com and cdnjs serve other apps.
  - `img-src` lacks nothing that patch pages need. `frame-ancestors 'none'` doesn't affect Wayback, which replays the
    original headers as `X-Archive-Orig-*`.
- **User impact:** none today. But with FE-4's raw-HTML path, an injected script would run, and the current markup
  makes moving to a nonce or `'self'`-only policy costly.
- **Severity:** Low
- **Recommendation:**
  - When doing FE-1 and FE-8, move the page scripts into `static/js/patch-*.js` and replace inline handlers with
    `addEventListener`.
  - Keep `'unsafe-inline'` for styles, since the `style="--pl-digits:…"` and home chart `style="top:…"` attributes
    rely on it.
  - Then patch pages could serve `script-src 'self' cdn.jsdelivr.net` (or `'self'` only, after FE-9).
  - Every design change this panel is likely to recommend (self-hosted assets, inline SVG, server-rendered SVG charts
    like trends, CSS-only toggles) is already allowed.
- **Confidence:** High
- **Kind:** Opportunity

## Strengths that matter for the tradeoffs (brief)
- **Server-rendered newer pages:** listing, coverage, trends (a server-rendered SVG chart) and compare are fully
  server-rendered and stay readable without JavaScript. Their toggles are links with `aria-current`, which gives each
  state its own address. This is the pattern to extend to `/patch/`.
- **Message page without JavaScript:** line links are real anchors in the HTML (`<span id="L5">` plus `<a href="#L5">`),
  the citation and correction blocks use `<details>`, and the page reads correctly without JavaScript
  (`shots/fe-nojs-message-1440.png`). All 978 messages default to the Plain Text tab, so `#L…` links resolve even with
  scripts off.
- **Focus styles:** `main.css` has a global `*:focus-visible` ring, and the newer templates add specific focus-visible
  styles. No finding here; the accessibility reviewer covers contrast.

## Feasibility notes for likely panel recommendations

| Likely recommendation | Cost | Notes and constraints |
|---|---|---|
| Make `/patch/` a lean hub, with the full lists on year, topic and source pages | Low to medium | Keep `id="year-YYYY"` anchors so old `/patch/#year-…` links still land. Point the home chart at `/patch/year/<y>/` (FE-12). |
| Views (cards, compact, expansion) as query-parameter links | Low | Reuse the `.trend-measure` markup. Works without JavaScript; each view gets an address. Add `noindex` and canonical as the index view already does for variants. |
| Unify the visual language across patch pages | Medium | Needs FE-8 first. Otherwise every change fights `.card a !important` and the inline overrides. CSS variables exist in `main.css` (`--bg-*`, `--accent-color`), so a token-based restyle is feasible. |
| Light theme or user theme switch | Medium to high | `color-modes.js` exists, but the hard-coded hex values in templates (`#d4b866`, `#48412b`, `#8ab`, the expansion badge colours) and the `!important` overrides would all need converting to variables. |
| Sticky in-page navigation (years, months, table of contents) | Low | Base offsets on `--navbar-height`; keep the stuck height under about 15 % of the viewport on phones (FE-3, FE-7). |
| Inline icons, self-hosted vendor files | Low | Allowed by the current CSP (`'self'`, `data:`). Shared `base.html` changes need a quick check of the other apps. |
| More client-side features (live filtering, infinite scroll) | Not recommended | Conflicts with the owner's no-JavaScript and archive goals, and with permanent addresses. Prefer server-rendered pages at fixed addresses. |
