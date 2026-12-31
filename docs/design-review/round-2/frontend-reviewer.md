> Appendix to [docs/design-review.md](../../design-review.md), design review round 2. This is the Frontend engineering report as written on December 31, 2026, against commit 5802fee9. All counts come from the development copy of the database and haven't been checked against production. Scratch file paths have been replaced with "(review scratch files, not kept)".

# Frontend engineering review, round 2: patch archive (FE-)

Reviewer: frontend engineering (responsive behaviour, component architecture, interaction states, implementation
quality, feasibility, performance). Measured on the review server http://127.0.0.2:8765 (Django runserver, no HTML
compression), **development copy of the data** (978 messages: 932 patch history, 46 context). Browser checks used
headless Firefox through WebDriver BiDi at 1440, 768, 390 and 320 px (plus 1920 and 2560), with JavaScript on and off.
My screenshots are `shots/fe-*.png` and my job files are in (review scratch files, not kept), both under
the review scratch folder (not kept).

## Overall assessment

Round 1's biggest engineering problem is fixed. `/patch/` went from 2.3 MB and 11,002 elements to **78 KB and 751
elements**, and it paints in 337 ms locally. The listing pages (years, year, topic, source) are server-rendered tables
that work completely without JavaScript, and the sitemap lists all 978 messages, 29 years, 10 topics and 22 sources.
For an archive meant to be preserved, that is the right base.

What remains is mostly about consistency and edges, not structure:

1. **The owner's width problem is real, and it is part of a wider pattern.** At 1440 px the front page is 1000 px wide
   and the results page is 1320 px. Across the patch pages there are seven widths, two card treatments and two kinds of
   page frame. All of them come from per-template inline `<style>` blocks. One shared page-shell class fixes this at low
   cost (FE-1).
2. **The 2 MB page moved to the results page.** Results have no paging and are rendered twice (cards and list), so
   "All collections" with no words is 2.19 MB and "the" is 2.4 MB with 14,816 elements (FE-2).
3. **Three regressions of round 1 fixes:**
   - Pages scroll sideways at 320 px again, because the new counts tables are too wide (B23).
   - With JavaScript off, the always-open menu (B28) inside the sticky navbar covers half a phone screen and hides
     every anchor target.
   - The machine-readable sidebar dates invent midnights, the same class of error B3 fixed in exports.

The CSP (`'unsafe-inline'` in `script-src` and `style-src`) does not block any recommendation here, and nothing below
needs a new library.

### Measurements (dev copy, raw HTML, no compression)

| Page | Bytes | gzip -6 | Elements | Links | Server time |
|---|---|---|---|---|---|
| `/patch/` (front) | 77,907 | 13,112 | 751 | 129 | 0.05 s |
| `/patch/?q=feign+death` (23 results) | 107,962 | 14,536 | 636 | 69 | 0.03 s |
| `/patch/?q=fixed` (548) | 1,421,908 | 148,143 | 7,272 | 1,119 | 0.23 s |
| `/patch/?q=the` (911) | 2,415,045 | 233,809 | 14,816 | 1,845 | 0.34 s |
| `/patch/?scope=all` (978, no words) | 2,194,315 | – | – | – | – |
| `/patch/view/1999-10-28-1` | 168,023 | 23,580 | 884 | 209 | 0.06 s |
| `/patch/view/2014-02-19-1` (long) | 179,736 | 31,664 | 1,118 | 297 | 0.06 s |
| `/patch/year/1999/` | 84,261 | 11,728 | 1,189 | 229 | 0.05 s |
| `/patch/topic/bug-fixes/` (largest list) | 319,934 | 22,307 | 5,932 | 1,302 | 0.26 s |
| `/patch/coverage/` | 121,624 | 16,434 | 1,551 | 492 | 0.14 s |
| `/patch/trends/?q=lich` | 76,781 | 13,332 | 600 | 94 | 0.02 s |

Every patch page makes 15 requests (18 on the front page, which also loads the Menuetto and Font Awesome fonts). Five
stylesheets block rendering: Bootstrap from jsDelivr, Font Awesome 5.7 from use.fontawesome.com, `main.css`,
`search.css` and `patch.css`. Seven scripts load at the end of the body. Locally, first contentful paint was 88–106 ms
on the message, year and search pages, 337 ms on the front page (fonts) and 468 ms for `?q=the`.

---

## Findings

### FE-1: Patch pages use seven widths and two visual shells; the front page and the results page differ in width, card style and heading size
- **Finding:** Confirmed: the front page is 1000 px wide and changes to 1320 px after a search. The same split runs
  through the whole app:
  - The width at 1440 px depends on the page: topics 900, front/years/year/topic/source 1000, coverage/trends 1100,
    results 1320, compare 1380, the correction page 832, and the message page has no limit (`container-fluid`).
  - At 768 px the listing pages are 736 px and the results page is 720 px, because `.listing-page { max-width: 1000px }`
    overrides Bootstrap's per-breakpoint max-width.
  - The search-form card is flat on the front page but has a gradient and shadow on the results page.
  - The front page's section headings are 16.8 px with a 42 px gap above them. The results page's "Search Results" is
    20 px with an 18 px gap.
  - The front and results pages have no outer panel. Every other patch page draws a panel (`main.css` `.container`)
    around its card.
- **Location:**
  - `patch/templates/patch/front.html:10` (`container py-4 listing-page front-page`, which includes both
    `index_style.html` and `listing_style.html`);
  - `index.html:14` (`container py-4`, `index_style.html` only);
  - `includes/listing_style.html:2-9` (`.listing-page { max-width:1000px }`, `.listing-page .card`, and
    `.listing-page h2 { margin:1.5rem 0 .5rem; font-size:1.05rem }`, which also hits the front page's `h2.h5`);
  - `includes/index_style.html:3-25` (global `.container.py-4` background and global `.card` gradient);
  - `topics.html:6`, `coverage.html:6`, `trends.html:6`, `compare.html:7`, `correction.html:8`;
  - `view_patch_message.html:425` (`container-fluid`).
- **Evidence:** Container widths measured in (review scratch files, not kept). Card style and gaps are measured in
  (review scratch files, not kept). Compare screenshots `shots/front-1440.png` with `shots/search-1440.png`, and
  `shots/year-1440.png` (outer panel) with `shots/front-1440.png` (no panel). The message reader runs to 126
  characters per line at 1920 px and 175 at 2560 px (`shots/fe-long-2560.png`). The listing pages stay at 1000 px.
- **User impact:** The page changes size and look when you go from browsing to searching and back, which is the
  front → results → year → message loop every researcher repeats. At 1920 px and wider, long message lines get hard to
  read, though the same messages are comfortable on the listing pages.
- **Severity:** Medium
- **Recommendation:**
  - Add one page-shell class to `static/css/patch.css` (for example `.patch-page { max-width: 1100px; margin-inline:
    auto }`) with a single card rule, and apply it on front, results, years, listings, topics, coverage and trends.
  - Allow two named exceptions: compare (two columns, wider) and the message page (reader plus sidebar; cap
    `container-fluid` at about 1400 px).
  - Remove the per-page `max-width` and `.x-page .card` rules, and stop including `listing_style.html` on the front
    page just for its table.
  - The smallest fix for the reported problem alone is to put `listing-page` on `index.html`'s container (one class).
    The results grid then shows three cards per row instead of four.
- **Confidence:** High
- **Kind:** UX problem

### FE-2: Search results have no paging and are rendered twice, so broad searches and empty refinements produce 1.4–2.5 MB pages
- **Finding:** The results page writes every match twice: once as cards and once as a hidden list (`display:none`).
  It has no paging. Several things a visitor can easily do produce a page of the whole archive:
  - choose Collection "All" and search with no words (`?scope=all`: 978 results, 2.19 MB);
  - enter only a From date;
  - enter an invalid date (`?start_date=garbage`: silently ignored, 932 results, 2.09 MB);
  - type a query that is only a space (`?q=+`: 932 results, 1.79 MB; the empty check uses `request.GET.get('q')`,
    which a space passes).
- **Location:** `patch/templates/patch/index.html:63-133` (`#search-results-cards` and `#search-results-list`, the
  same loop twice); `patch/views.py` around lines 277-300 (the front-page gate and `search_patches`, no paging).
- **Evidence:** The two loops render 913 card blocks and 911 list rows for `?q=the`. Weights are in the table above.
  `?q=the` takes 342 ms on the server and 510 ms to domInteractive, with 14,816 elements. These pages are
  `noindex,follow`, so crawlers aren't affected, but people and assistive technology are.
- **User impact:** Round 1's main defect (C1, 2.3 MB) is back, reached one click away from the new front page. On a
  phone, a 14,800-element page is slow to scroll and search, and the duplicate list doubles what a screen reader's
  element lists contain.
- **Severity:** High
- **Recommendation:**
  1. Render the results once. Either drop the List view (it differs only in excerpt length and a heading), or keep one
     markup and switch a class.
  2. Page the results at 100 per page with `?page=` links, which are server-rendered and work without JavaScript. The
     CSV and JSON downloads already return the whole result set.
  3. Treat a whitespace-only `q` as empty (`.strip()`).
  4. When a date doesn't parse, say so above the results instead of dropping it silently (see FE-10).
  - Cost: low for 1 and 3, low to medium for 2.
- **Confidence:** High
- **Kind:** Defect

### FE-3: Regression of B23: four pages scroll sideways at 320 px again
- **Finding:** At 320 px the page is wider than the viewport, and you can scroll it sideways (scrollX reached 23 px):
  - front page: 344 px, from the "By year" counts table;
  - `/patch/year/`: 344 px, from the same table;
  - `/patch/topics/`: 384 px, from `.topics-table`;
  - results page: 326 px, from `.results-download` in a `d-flex justify-content-between` row that doesn't wrap.
- **Location:**
  - `includes/listing_style.html`: the comment "Tables of counts (by year) fit, so they stay tables", and the
    `:not(.counts-table)` exclusions in the phone media query;
  - `topics.html` (`.topics-table`);
  - `index.html:18` (`d-flex justify-content-between align-items-center mb-3` with no `flex-wrap`).
- **Evidence:** (review scratch files, not kept) (sw values at 320). Overflowing elements are listed by
  (review scratch files, not kept): the counts table is 301 px wide inside a 268 px card body, with four columns at 0.75 rem
  padding. Round 1 recorded "No page wider than the viewport at 320, 390, 768 px (measured)" for B23.
- **User impact:** WCAG 1.4.10 Reflow fails on the front page and the years index. At 400 % zoom on a desktop
  (equivalent to 320 CSS px) the year counts need sideways scrolling.
- **Severity:** Medium
- **Recommendation:**
  - Below 400 px, reduce `.counts-table` cell padding to about `0.5rem 0.35rem`, or let the "Patch history" header
    wrap. This gains the 33 px needed.
  - Give the topics table's word column `overflow-wrap:anywhere`, or stack it as the listing tables do.
  - Add `flex-wrap: wrap` to the results header row.
  - Add the three pages to whatever check guards B23.
  - Cost: low (CSS only).
- **Confidence:** High
- **Kind:** Defect

### FE-4: Without JavaScript, the sticky navbar with its forced-open menu covers half a phone screen and hides every anchor target; on desktop it misaligns the menu
- **Finding:** B28 shows the collapsed menu open when JavaScript is off (`<noscript><style>#navbarText {display:block
  !important}`). The navbar is also `position: sticky`, so on phones that open menu stays fixed over the page:
  - At 320×640 the navbar is **336 px**, 52 % of the screen.
  - Jumping to `/patch/year/1999/#m-1999-10` puts the "October 1999" heading at y=107, under the navbar.
  - The same happens to `#d-` date anchors and `#L` line links (L14 at y=56 under a 336 px bar at 390 px).
  - The rule isn't limited to small screens, so at 1440 px `#navbarText` becomes `display:block` instead of flex. The
    nav links shrink from 80 to 54 px tall and sit at the top of the bar.
- **Location:** `templates/base.html:44` (the noscript style); `static/css/main.css:707-714` (`.navbar { position:
  sticky }`).
- **Evidence:** Screenshots `shots/fe-nojs-year-month-320.png` (the heading hidden under the open menu) and
  `shots/fe-nojs-message-1440.png` (desktop links top-aligned). Measured in (review scratch files, not kept) and
  (review scratch files, not kept).
- **User impact:** The owner values pages that work without JavaScript. Those readers lose half the screen on every
  patch page, and none of the archive's permanent `#m-`, `#d-` or `#L` links land visibly. This is a regression
  introduced by B28.
- **Severity:** Medium
- **Recommendation:** Put the noscript rule inside `@media (max-width: 991.98px)`, and in the same block set
  `.navbar { position: static }`. Without JavaScript the menu then scrolls away with the page and the desktop navbar is
  untouched. Cost: a few lines.
- **Confidence:** High
- **Kind:** Defect

### FE-5: Machine-readable dates in the message sidebar invent midnights (same class as B3)
- **Finding:** The sidebar's month list writes `<time datetime="{{ patch.patch_date|as_written|date:'c' }}">`. For the
  many messages that give only a day, this emits `1999-02-01T00:00:00`, a time no source states. On
  `/patch/view/1999-10-28-1`, 41 sidebar entries carry an invented `T00:00:00`. The app already has the right filter,
  `written_iso` (`patch/templatetags/patch_dates.py:27-36`). It gives `1999-10-13` or `1999-10-28T07:00`, and the
  listing tables and `article:published_time` already use day-only or written values correctly.
- **Location:** `patch/templates/patch/view_patch_message.html:806`.
- **Evidence:** `grep -c 'datetime="[0-9-]*T00:00:00"'` on the 1999-10-28-1 page gives 41. The sidebar is on all 978
  message pages.
- **User impact:** Scrapers, citation tools and the Internet Archive's metadata extractors read `datetime` attributes.
  The owner's verified-accuracy rule applies to machine-readable claims too, and B3 fixed exactly this in the exports.
- **Severity:** Medium
- **Recommendation:** Use `|written_iso` there. This is a one-word change. The RSS `pubDate` needs a time by format
  and can stay as it is.
- **Confidence:** High
- **Kind:** Defect

### FE-6: On phones, results start 1.9 screens down; the full form is re-shown above every result list
- **Finding:** The search form (seven fields plus the four-line collection definition) is 1,048 px tall at 390 px. On
  `/patch/?q=feign+death` the results heading is at y=1194 and the first result at y=1573 on an 844 px screen. On the
  front page, "By year" starts at y=1218. Round 1 recorded this as PRD-15 and C1. It now applies to both pages, because
  both include `search_form.html`.
- **Location:** `patch/templates/patch/includes/search_form.html` (every field expanded; `#scope-help` paragraph
  always shown).
- **Evidence:** `shots/search-390.png` shows only the form in the first screen. Measured in (review scratch files, not kept).
- **User impact:** After a search on a phone, the visitor sees their own form again, and nothing shows the search
  worked until they scroll two screens.
- **Severity:** Medium
- **Recommendation:**
  - Keep the words box and the Search button visible.
  - Put dates, topic, source, collection and sort in a native `<details>` ("Refine: dates, topic, source…"). It works
    without JavaScript and archives cleanly. Open it when one of those filters is active, so the active filters stay
    visible.
  - Move the collection definition into that block, or under the Collection select.
  - Cost: low; it is markup in one include, with no JavaScript.
  - Alternative with no layout change: add a "23 results ↓" skip link under the words box.
- **Confidence:** High
- **Kind:** UX problem

### FE-7: The message page's month sidebar is half of each page's bytes, and without JavaScript 11 of its 12 months are behind dead buttons
- **Finding:**
  - On 1999-10-28-1 the sidebar is 85,665 of 167,995 bytes (51 %) and 732 elements. It lists every message of the
    year, which is what `/patch/year/1999/` already does (84 KB).
  - It is a Bootstrap accordion, so with JavaScript off only the current month is visible (1 of 12 panes) and the
    other month buttons do nothing.
  - Each entry also shows its date twice (the title "October 13, 1999" and then "Oct 13, 1999").
- **Location:** `view_patch_message.html:782-819` (the `accordion` with `data-bs-toggle="collapse"`).
- **Evidence:** Byte split measured in (review scratch files, not kept). With JavaScript off, `accordionOpen` was 1/12
  ((review scratch files, not kept)). Screenshot: `shots/fe-nojs-message-1440.png`.
- **User impact:** Every message page sends a copy of its year's index. Without JavaScript, and in archive replays where
  Bootstrap's CDN script wasn't captured, the year navigation is mostly unreachable.
- **Severity:** Low
- **Recommendation:** Either
  1. use one native `<details>` per month (`open` on the current month): the same look with no JavaScript, and it
     works in archives; or
  2. show only the current month's messages, with a link to `/patch/year/<y>/#m-YYYY-MM`. That roughly halves the page
     and removes the duplicate.
  - Both are low cost. Option 1 keeps the current behaviour exactly.
- **Confidence:** High
- **Kind:** Opportunity

### FE-8: Plain-text reader at 320 px is 16 characters wide (C14, still open)
- **Finding:** On a phone the line text column is 143 px at 320 px (16 monospace characters) and 213 px at 390 px (24
  characters). The padding stacks up:
  - `main.main-content` 16 px;
  - `container-fluid` 16 px;
  - card border 2 px;
  - `.card-body` 16 px;
  - `pre` 17 px;
  - a line-number gutter of about 43 px (digits, the dagger column and the copy button);
  - 16 px on the right.
- **Location:** `view_patch_message.html` (`.pl-lines`, `.pl-line` padding rules near lines 120-130, and the
  `@media (max-width: 991px)` block at 326); `static/css/main.css:1236-1239`.
- **Evidence:** `shots/fe-line14-320.png` (line 14 breaks into seven rows). Measured in (review scratch files, not kept).
- **User impact:** On phones, reading and citing line ranges (the feature the line notes depend on) means many short
  wrapped lines, so the line numbers are far apart.
- **Severity:** Medium
- **Recommendation:** Below 576 px, set `.card-body` and `pre.patch-plaintext` padding to about 0.5 rem and drop
  `container-fluid`'s side padding. That makes the text about 205 px (23 characters) at 320 px and about 275 px (31
  characters) at 390 px. The gutter must stay, because line links rely on it. Cost: low (CSS only).
- **Confidence:** High
- **Kind:** UX problem

### FE-9: Anonymous pages still can't be cached: base.html puts a CSRF token on every page (C20, still open)
- **Finding:** Every patch response sends `Set-Cookie: csrftoken=…` and `Vary: Cookie`, with no `ETag`, no
  `Last-Modified` and no `Cache-Control`. The cause is `templates/base.html:7`,
  `<meta name="csrf-token" content="{{ csrf_token }}">`: reading `csrf_token` in any template makes Django set the
  cookie, including on pages with no form. Static files are already served with hashed names
  (`ForgivingManifestStaticFilesStorage`), so long cache lifetimes there are safe.
- **Location:** `templates/base.html:7`; `EQMacEmu_Players/settings.py:142-159` (no `ConditionalGetMiddleware`).
- **Evidence:** `curl -D -` on `/patch/`, `/patch/year/1999/` and `/patch/view/1999-10-28-1` (headers quoted in my
  notes). Production compression wasn't checked: the CSP lists `static.cloudflareinsights.com`, which suggests
  Cloudflare in front, but that is not verified.
- **User impact:** Listing and message pages change only when the archive is edited, yet each visit downloads them
  again. A shared cache can't store pages that set a cookie.
- **Severity:** Low
- **Recommendation:**
  - Emit the meta tag only on pages whose scripts post (`{% block csrf_meta %}`). The site search modal should be
    checked first, in case it posts.
  - Add `django.middleware.http.ConditionalGetMiddleware`, which gives ETags at the cost of rendering.
  - Optionally, give anonymous listing and message pages `Cache-Control: public, max-age=300`.
  - Check production with `curl -sI -H 'Accept-Encoding: br,gzip' https://<host>/patch/year/1999/`.
  - Cost: low, but the token's users need auditing.
- **Confidence:** Medium (the production headers weren't seen)
- **Kind:** Opportunity

### FE-10: Empty and error states don't say why (FE-16, still open)
- **Finding:**
  - A reversed date range (`?start_date=2001-01-01&end_date=1999-01-01`) gives "0 … found" and "No patches found
    matching your criteria." with no mention of the dates.
  - An invalid date is dropped without notice (FE-2).
  - An unknown topic combined with words (`?tag=nonexistent&q=lich`) silently gives 0 results.
  - `?tag=nonexistent` alone gets a **301** to `/patch/topic/nonexistent/`, which is a 404: a permanent redirect to a
    page that doesn't exist.
  - The empty card-grid message is a `col-12` div inside a CSS grid, so it fills one 300 px cell rather than the row.
- **Location:** `patch/views.py:264-266` (the redirect taken for any slug); `index.html:90-94` (empty state);
  `search_patches` date parsing.
- **Evidence:** Status codes and bodies from the probe in my notes. For example, `/patch/?q=1999-10-28` returns 0 with
  no hint, although `/patch/view/1999-10-28-1` exists.
- **User impact:** A researcher who swaps the dates or mistypes a topic can conclude that the archive has nothing.
  The 301 to a 404 can be cached by browsers.
- **Severity:** Low
- **Recommendation:**
  - Say "From is after To" or "'garbage' isn't a date" above the results.
  - Redirect only when the slug is a known topic (otherwise show the results page with "No topic 'nonexistent'").
  - Make the empty message `grid-column: 1 / -1`.
  - A query shaped like a date could add "Messages dated 1999-10-28: …" (round 1 PRD-16).
  - Cost: low.
- **Confidence:** High
- **Kind:** UX problem

### FE-11: "Hide context" gives no visible feedback and leaves counts stale (C18, still open; now on three page types)
- **Finding:** After a click, the button still says "Hide context", and its colour, background and border are
  unchanged. Only `aria-pressed` flips. The "October 1999 (6)" heading still says 6 while 5 rows show, and the summary
  still says "84 patch history, 13 context". The state isn't remembered between years. The button is now on the year,
  topic and source pages.
- **Location:** `patch/templates/patch/listing.html:27-29` and its script at lines 64-77. `patch.css` has no
  `[aria-pressed="true"]` style.
- **Evidence:** (review scratch files, not kept) (styles before and after identical); `shots/fe-year-hidecontext-1440.png`.
- **User impact:** Low. The rows disappear, but a visitor going back to the page can't tell the list is filtered.
- **Severity:** Low
- **Recommendation:**
  - Toggle the label ("Show context (13)").
  - Style `[aria-pressed=true]` in `patch.css`.
  - Optionally keep the choice in `sessionStorage`.
  - Leave the counts as they are, but label them "including context". Recomputing them in JavaScript would make the
    page disagree with its no-JavaScript form.
  - Cost: low.
- **Confidence:** High
- **Kind:** UX problem

### FE-12: The Formatted tab is a dead control without JavaScript (evidence for the deferred decision)
- **Finding:** With JavaScript off, the "Formatted" and "Plain Text" tab buttons both show, but only the Plain Text pane
  is displayed (Bootstrap hides inactive `.tab-pane`s), and the Formatted button does nothing. On the dev copy, Plain
  Text is the default for all 978 messages (`default_tab` is "markdown" only when `markdown_edited`). The Formatted
  pane costs 4.9 KB (1999-10-28-1) to 20 KB (2014-02-19-1) per page.
- **Location:** `view_patch_message.html:565-600`; `patch/views.py:438`.
- **Evidence:** (review scratch files, not kept): panes `markdown-tab-pane:false`, `plaintext-tab-pane:true`, with both tab
  buttons visible.
- **User impact:** For no-JavaScript readers and some archive replays, it is a button that does nothing. Everyone else
  sees a second rendering of text that the B2 work showed is risky to reinterpret.
- **Severity:** Low
- **Recommendation:** This is the owner's call (deferred). Engineering facts:
  - Keeping the tab is fine if the tab list is hidden until JavaScript runs (add a `hidden` attribute that the script
    removes), so no-JavaScript readers get only the plain text.
  - Retiring the tab removes about 5–20 KB per page, the `render_patch_markdown` path and its B2 tests.
  - Either way, cost is low.
- **Confidence:** High
- **Kind:** Opportunity

### FE-13: Inline CSS and JavaScript still define the patch components (C19, still open); this is the reason FE-1 and FE-3 happen
- **Finding:**
  - The card is restyled in eight places: `index_style` (global `.card`), `listing_style`, `topics`, `coverage`,
    `trends`, `compare`, `correction` and the message page.
  - `index_style.html` still carries 84 `!important`s and global overrides of `.card`, `.text-muted`, `.btn-primary`
    and `.text-decoration-none`, which leak onto any page that includes it.
  - Each message page inlines 19.5 KB of CSS (103 `!important`s) and 17.6 KB of JavaScript. Repeated across 978 pages,
    none of it can be cached.
  - `static/css/patch.css` (75 lines) holds only links, headings, code and the date-basis tag.
  - The results toggle uses inline `onclick` and the global `event` object (`index.html:52-55` and 136-141).
- **Location:** `patch/templates/patch/includes/index_style.html`, `includes/listing_style.html`,
  `view_patch_message.html:17-422` (CSS) and `821-1057` (JavaScript); `static/css/patch.css`.
- **Evidence:** Counts per page from the `<style>` and `<script>` scan in my notes. For example `/patch/view/…` has
  4 style blocks (19,533 B) and 4 inline scripts (17,644 B). Whitespace from template indentation is 40 % of the
  message page (66 KB of 168 KB).
- **User impact:** Indirect. Every fix of a shared part has to be made N times, which is how the front page ended up
  with two style sets and a different width.
- **Severity:** Low
- **Recommendation:**
  - Move the card, table, form, toggle and page-shell rules into `patch.css` as FE-1 is fixed, page by page, not all
    at once.
  - Move the message page's script to `static/js/patch-message.js`, with page data in `data-` attributes or
    `json_script` (already used for `line-notes-data`).
  - The CSP allows this today, and afterwards patch pages could drop `'unsafe-inline'` from `script-src`.
  - Cost: medium overall, low per page.
- **Confidence:** High
- **Kind:** Opportunity

### FE-14: Unused and duplicate vendor code on every patch page (C20, still open)
- **Finding:** Patch pages load:
  - jQuery 3.7.1;
  - Bootstrap's bundle (which includes Popper) **and** a separate Popper 2.11.8;
  - Tippy 6.3.7 and `item-tooltips.js`, which are for database item tooltips that no patch page uses;
  - the whole Font Awesome 5.7 stylesheet and font, for about four icons.
  - The patch templates use no jQuery.
- **Location:** `templates/base.html:27-34` and `86-104`.
- **Evidence:** 7 scripts and 5 blocking stylesheets per page ((review scratch files, not kept)); `grep` finds no `$(` or
  `jQuery` in `patch/templates`.
- **User impact:** Small. It adds two third-party origins to the critical path (jsDelivr and use.fontawesome.com),
  and archive copies depend on those CDNs being captured.
- **Severity:** Low
- **Recommendation:** The other apps need these, so don't remove them site-wide. Wrap Tippy, the separate Popper and
  `item-tooltips.js` in a `{% block tooltip_js %}` that `patch/base.html` empties. Replace the patch app's Font Awesome
  icons with inline SVG (the copy buttons already use inline SVG), so patch pages can skip `all.css`. Cost: low.
- **Confidence:** High
- **Kind:** Opportunity

### FE-15: Line links without JavaScript: single lines jump correctly but aren't marked; ranges don't move
- **Finding:** With JavaScript off, `#L14` scrolls the line just under the navbar (y=100 at 1440 px; `scroll-margin-top`
  works), but nothing marks it: there is no `:target` style. `#L13-L15` doesn't scroll at all, because no element has
  that id. With JavaScript on, both work (`shots/fe-line13-15-390.png`).
- **Location:** `view_patch_message.html` CSS around lines 120-160 (`.pl-line.pl-selected` exists, `:target` doesn't).
- **Evidence:** (review scratch files, not kept) (lineTop 100, background transparent, JavaScript off).
- **User impact:** Citations of single lines viewed in archive copies or without scripts land correctly but unmarked.
- **Severity:** Low
- **Recommendation:** Add `.pl-line:target` with the same style as `.pl-selected`. That is one CSS selector. Ranges
  can't work without JavaScript and needn't.
- **Confidence:** High
- **Kind:** Opportunity

---

## Works well; leave as is

- **Front page weight and structure:** 78 KB, 751 elements, server-rendered, and no list of the whole archive. C1 and
  round 1 FE-1 are fixed.
- **Listing pages:**
  - Plain tables, complete without JavaScript.
  - The "Hide context" button is `hidden` until its script runs, so no-JavaScript readers never see a dead control.
  - Month headings and `#d-` anchors use `scroll-margin-top` from the measured navbar height (`--navbar-height`, set
    by `base.js`).
  - The release row sits correctly between March 11 and 16 on the 1999 page.
- **Trends draws its chart as server-side SVG,** so it works with JavaScript off (`shots/fe-nojs-trends-1440.png`).
- **Crawlability:**
  - The sitemap index covers 978 messages, 29 years, 10 topics and 22 sources.
  - Search and refinement pages are `noindex,follow`; fixed pages have canonicals.
  - `?tag=` and `/patch/tag/<old>/` 301 to the topic pages.
- **Static assets have hashed names** (manifest storage), so the caching recommendation in FE-9 is safe.
- **Line-number gutter:**
  - Numbers and daggers are CSS generated content (`::before { content: attr(data-line) }`), so copied text stays
    clean.
  - Each line has a real `id="L<n>"`.
  - With JavaScript, single lines centre and ranges land below the navbar at 390 px.
- **Interaction plumbing:** the bfcache `pageshow` handler resets the "Loading…" button and the progress bar, and
  download links skip the progress bar (B29 and B30 hold).
- **Server time** is 13–60 ms for every fixed page except the largest topic list (0.26 s), and that is acceptable.

## Feasibility of recommendations the other specialists are likely to make

| Likely recommendation | Feasible? | Cost | Notes and constraints |
|---|---|---|---|
| One page width across patch pages (the owner's issue) | Yes | Low | One shell class in `patch.css` (FE-1); compare and message are named exceptions. No URL impact. |
| Fold search refinements on phones / results nearer the top | Yes | Low | Native `<details>` works without JavaScript and archives cleanly (FE-6). |
| Paging and "oldest first" in search | Yes | Low–Medium | `?page=` and `?sort=oldest` are query parameters on noindex pages, so not permanent addresses. Exports already return everything. |
| "N more in context" hint on the results page | Yes | Low | One extra count query using the same search with the other scope. |
| Label Previous/Next with dates; "Index" goes to the year page at `#d-` | Yes | Low | Data is already in the view (`prev_patch`, `next_patch`, `timeline_url`). `Index` currently links to `patch:index`. |
| Plain Text tab first, or retire Formatted | Yes | Low | See FE-12; retiring it also removes no-JavaScript dead controls. Owner decision (deferred). |
| Compact message header (definition list) | Yes | Low–Medium | Template and CSS only. Keep `<time datetime>` and use `written_iso` (FE-5). |
| `aria-pressed`, `aria-current` on the "Patch Archive" nav link and on toggles | Yes | Low | The navbar has no active state for patch pages today (`templates/includes/navbar.html:274-277`). A context processor or `request.resolver_match.app_name == 'patch'` check is enough. |
| "/" only from the page body (T10); stop the placeholder rotating | Yes | Low | `static/js/search.js`. Site-wide chrome, so test on the other apps too. |
| Line-link feedback and touch ranges (C16) | Yes | Low–Medium | The live regions (`#pl-status`) already exist; a ":target" style gives a no-JavaScript fallback (FE-15). |
| Correction flow keeps its place (C17) | Yes | Low | Point the login link's `?next=` at the standalone correction page (`/patch/view/<slug>/correction/`), which already shows the form open, instead of the message page; carry `next` through registration. |
| Exports or feeds on year, topic and source pages | Yes | Low | Export views already accept filters (`results_export_query`). Use `download` links so the progress bar isn't stuck. |
| Source-page profiles | Yes | Low | Server-rendered text; verified-only applies to what the profile claims. |
| Archive mode or hiding the database chrome | Not recommended | – | Rejected by the owner (the site is more than patches). Per-app vendor trimming (FE-14) gets the performance gain without it. |
| Client-side filtering or a JavaScript search UI | Not recommended | Medium | It would break the no-JavaScript and archive rule. Server-side refinements already cover it. |
| Tightening the CSP (`'unsafe-inline'` removed) | Later | Medium | Only after FE-13 moves the inline scripts out. The current CSP blocks nothing proposed here. |
| Infinite scroll or "load more" on lists | Not recommended | – | Hurts crawlability and archive capture. Use plain `?page=` links on noindex search pages, and keep the fixed listings on one page each. |
